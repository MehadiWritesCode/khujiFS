import json
import os
import re
import secrets
import sqlite3
import time
from pathlib import Path

from khujifs.ops.fileops import TOKEN_TTL_SECONDS, Plan, Result, _finish, _log, ensure_log
from khujifs.ops.fileops import undo as _undo_file_operation
from khujifs.policy.names import MAX_ITEMS, validate_component
from khujifs.policy.paths import containing_root, enabled_roots, is_within

CREATE = "CREATE"


def _norm(path) -> str:
    return os.path.normcase(os.path.abspath(str(path)))


def _pick_root(roots, parts):
    """Return (root, remaining parts, problems). The first part may name a root folder."""
    if not roots:
        return None, parts, ["no indexed folder yet; scan a folder first"]
    if parts:
        named = [r for r in roots if r.name.lower() == parts[0].lower()]
        if named:
            return named[0], parts[1:], []
    if len(roots) == 1:
        return roots[0], parts, []
    names = ", ".join(r.name or str(r) for r in roots)
    return None, parts, [f"more than one indexed folder; start the location with one of: {names}"]


def preview_create(conn, items, parent: str = "", now=None) -> Plan:
    """Plan new folders and empty files. items is a list of (kind, relative_path) with
    kind 'folder' or 'file' and '/' as separator. Changes nothing on disk."""
    ensure_log(conn)
    now = time.time() if now is None else now
    parts = [p for p in re.split(r"[\\/]+", parent or "") if p]
    root, parts, problems = _pick_root(enabled_roots(conn), parts)

    if not items:
        problems.append("nothing to create")
    if len(items) > MAX_ITEMS:
        problems.append(f"too many items (limit {MAX_ITEMS})")

    entries = []
    base = None
    if root is not None and not problems:
        for part in parts:
            problems += validate_component(part, "folder")
        if not problems:
            base = root.joinpath(*parts) if parts else root
            if not is_within(base, root):
                problems.append("the location is outside the indexed folder")
            elif not base.is_dir():
                problems.append(f"the location does not exist: {base}")

    if base is not None and not problems:
        planned_dirs, seen = set(), set()
        ordered = sorted(items, key=lambda it: (0 if it[0] == "folder" else 1, it[1].count("/")))
        for kind, rel in ordered:
            comps = [c for c in rel.split("/") if c != ""]
            if not comps:
                problems.append("a name is empty")
                continue
            bad = []
            for i, comp in enumerate(comps):
                bad += validate_component(comp, kind if i == len(comps) - 1 else "folder")
            if bad:
                problems += bad
                continue
            path = base.joinpath(*comps)
            if not is_within(path, root):
                problems.append(f"{rel}: outside the indexed folder")
            elif str(path).lower() in seen:
                problems.append(f"{rel}: listed twice")
            elif os.path.lexists(path):
                problems.append(f"{rel}: already exists (files are never overwritten)")
            elif not (_norm(path.parent) == _norm(base) or path.parent.is_dir()
                      or _norm(path.parent) in planned_dirs):
                problems.append(f"{rel}: its folder does not exist and is not being created")
            else:
                seen.add(str(path).lower())
                if kind == "folder":
                    planned_dirs.add(_norm(path))
                entries.append((kind, path))

    if problems:
        _log(conn, CREATE, str(root) if root else "", "", None, 0, "rejected", None, now, None,
             "; ".join(problems))
        return Plan(False, CREATE, source=str(base or root or ""), problems=problems)

    payload = json.dumps([[k, str(p)] for k, p in entries], ensure_ascii=False)
    token = secrets.token_urlsafe(16)
    expires = now + TOKEN_TTL_SECONDS
    op_id = _log(conn, CREATE, str(root), payload, None, 0, "planned", token, now, expires)
    labels = [f"{kind}: {path}" for kind, path in entries]
    return Plan(True, CREATE, op_id, token, str(base), f"{len(entries)} item(s)", 0, expires,
                items=labels)


def _remove_created(created) -> None:
    """Take back what was just created: only empty files and empty folders."""
    for kind, path in reversed(created):
        try:
            if kind == "file":
                if path.is_file() and path.stat().st_size == 0:
                    path.unlink()
            else:
                path.rmdir()
        except OSError:
            pass


def _index_files(conn, root, files) -> None:
    """Make new files visible to filename search at once (content is read later)."""
    try:
        row = None
        for r in conn.execute("SELECT root_id, path FROM index_roots WHERE enabled = 1").fetchall():
            if _norm(r["path"]) == _norm(root):
                row = r
                break
        if row is None:
            return
        for p in files:
            st = os.stat(p)
            existing = conn.execute(
                "SELECT file_id FROM files WHERE current_path = ?", (str(p),)).fetchone()
            if existing:
                conn.execute(
                    "UPDATE files SET size = ?, modified_at = ?, status = 'active', "
                    "indexed_mtime = NULL WHERE file_id = ?",
                    (st.st_size, st.st_mtime, existing["file_id"]))
            else:
                conn.execute(
                    "INSERT INTO files(root_id, current_path, name, extension, size, modified_at) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (row["root_id"], str(p), p.name, p.suffix.lower().lstrip("."),
                     st.st_size, st.st_mtime))
        conn.commit()
    except sqlite3.Error:
        pass  # the files exist; the next start-up scan will pick them up


def execute_create(conn, token: str, now=None) -> Result:
    """Create a previewed plan. The token is single-use and short-lived, and every
    check is repeated here because the disk may have changed since the preview."""
    ensure_log(conn)
    now = time.time() if now is None else now
    row = conn.execute("SELECT * FROM operation_log WHERE token = ?", (token,)).fetchone()
    if row is None:
        return Result(False, "unknown approval token")
    op_id = row["operation_id"]
    if row["op_type"] != CREATE:
        return Result(False, "this token belongs to a different kind of operation", op_id)
    if row["status"] != "planned":
        return Result(False, "this approval token was already used or is no longer valid", op_id)
    if now > row["expires_at"]:
        _finish(conn, op_id, "expired", "approval token expired", now)
        return Result(False, "approval token expired; create a new preview", op_id)

    try:
        entries = [(kind, Path(p)) for kind, p in json.loads(row["destination"])]
    except (ValueError, TypeError):
        _finish(conn, op_id, "failed", "the stored plan is unreadable", now)
        return Result(False, "the stored plan is unreadable", op_id)

    root = Path(row["source"])
    problems = []
    if containing_root(root, enabled_roots(conn)) is None:
        problems.append("the folder is no longer an indexed folder")
    planned = set()
    for kind, path in entries:
        problems += validate_component(path.name, kind)
        if not is_within(path, root):
            problems.append(f"outside the indexed folder: {path}")
        elif os.path.lexists(path):
            problems.append(f"already exists: {path}")
        elif not (path.parent.is_dir() or _norm(path.parent) in planned):
            problems.append(f"its folder does not exist: {path}")
        if kind == "folder":
            planned.add(_norm(path))
    if problems:
        message = "; ".join(problems)
        _finish(conn, op_id, "failed", message, now)
        return Result(False, message, op_id)

    created = []
    try:
        for kind, path in entries:
            if kind == "folder":
                path.mkdir()
            else:
                with open(path, "x", encoding="utf-8"):  # "x": never overwrite
                    pass
            created.append((kind, path))
    except OSError as exc:
        _remove_created(created)
        message = f"OS error: {exc}; what was already created has been taken back"
        _finish(conn, op_id, "failed", message, now)
        return Result(False, message, op_id)

    _index_files(conn, root, [p for kind, p in created if kind == "file"])
    _finish(conn, op_id, "done", "ok", now)
    return Result(True, f"created {len(created)} item(s) in {root}", op_id)


def undo_create(conn, operation_id: int, now=None) -> Result:
    """Remove what a create operation made, but only if it is still empty.
    Edited files and folders holding other files are never touched.
    Empty items hold no data, so they are removed directly, not via the Recycle Bin."""
    ensure_log(conn)
    now = time.time() if now is None else now
    row = conn.execute(
        "SELECT * FROM operation_log WHERE operation_id = ?", (operation_id,)).fetchone()
    if row is None:
        return Result(False, "unknown operation id")
    if row["op_type"] != CREATE:
        return Result(False, "not a create operation", operation_id)
    if row["status"] != "done":
        return Result(False, f"only completed operations can be undone (status: {row['status']})",
                      operation_id)
    try:
        entries = [(kind, Path(p)) for kind, p in json.loads(row["destination"])]
    except (ValueError, TypeError):
        return Result(False, "the stored plan is unreadable", operation_id)

    root = Path(row["source"])
    problems, removable = [], set()
    for kind, path in entries:
        if kind != "file" or not os.path.lexists(path):
            continue
        if not is_within(path, root) or path.is_symlink() or not path.is_file():
            problems.append(f"not removed (unexpected item): {path}")
        elif path.stat().st_size != 0:
            problems.append(f"not removed (the file was edited): {path}")
        else:
            removable.add(_norm(path))
    for kind, path in entries:
        if kind != "folder" or not os.path.lexists(path):
            continue
        if not is_within(path, root) or path.is_symlink() or not path.is_dir():
            problems.append(f"not removed (unexpected item): {path}")
        elif any(_norm(child) not in removable for child in path.iterdir()):
            problems.append(f"not removed (the folder holds other files): {path}")
    if problems:
        return Result(False, "cannot undo: " + "; ".join(problems), operation_id)

    removed = 0
    try:
        for kind, path in reversed(entries):
            if not os.path.lexists(path):
                continue
            if kind == "file":
                path.unlink()
                conn.execute("UPDATE files SET status = 'deleted' WHERE current_path = ?",
                             (str(path),))
            else:
                path.rmdir()
            removed += 1
    except OSError as exc:
        conn.commit()
        return Result(False, f"OS error while undoing: {exc}", operation_id)
    conn.execute("UPDATE operation_log SET status = 'undone', undone_at = ? WHERE operation_id = ?",
                 (now, operation_id))
    conn.commit()
    return Result(True, f"removed {removed} empty item(s) that this operation created", operation_id)


def undo_any(conn, operation_id: int, now=None) -> Result:
    """Undo a create with undo_create, anything else with the move undo."""
    ensure_log(conn)
    row = conn.execute(
        "SELECT op_type FROM operation_log WHERE operation_id = ?", (operation_id,)).fetchone()
    if row is not None and row["op_type"] == CREATE:
        return undo_create(conn, operation_id, now)
    return _undo_file_operation(conn, operation_id, now)
