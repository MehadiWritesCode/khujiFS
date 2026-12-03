import os
import secrets
import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path

from khujifs.policy.paths import (
    check_destination_dir,
    check_source,
    containing_root,
    enabled_roots,
    is_within,
    resolve_destination,
)

TOKEN_TTL_SECONDS = 300
MOVE, COPY = "MOVE", "COPY"

LOG_SCHEMA = """
CREATE TABLE IF NOT EXISTS operation_log (
    operation_id INTEGER PRIMARY KEY AUTOINCREMENT,
    op_type      TEXT NOT NULL,
    source       TEXT NOT NULL,
    destination  TEXT NOT NULL,
    file_id      INTEGER,
    size         INTEGER,
    status       TEXT NOT NULL,
    token        TEXT UNIQUE,
    created_at   REAL NOT NULL,
    expires_at   REAL,
    executed_at  REAL,
    undone_at    REAL,
    message      TEXT
);
"""


@dataclass
class Plan:
    ok: bool
    op: str
    operation_id: int | None = None
    token: str | None = None
    source: str = ""
    target: str = ""
    size: int = 0
    expires_at: float = 0.0
    problems: list[str] = field(default_factory=list)
    items: list[str] = field(default_factory=list)  # CREATE: what will be made


@dataclass
class Result:
    ok: bool
    message: str
    operation_id: int | None = None


def ensure_log(conn) -> None:
    conn.executescript(LOG_SCHEMA)


def _same(a, b) -> bool:
    return os.path.normcase(os.path.abspath(str(a))) == os.path.normcase(os.path.abspath(str(b)))


def _free_bytes(path) -> int:
    p = Path(path)
    while not p.exists() and p != p.parent:
        p = p.parent
    return shutil.disk_usage(p).free


def _log(conn, op, source, target, file_id, size, status, token, now, expires, message=""):
    cur = conn.execute(
        "INSERT INTO operation_log(op_type, source, destination, file_id, size, status, "
        "token, created_at, expires_at, message) VALUES (?,?,?,?,?,?,?,?,?,?)",
        (op, str(source), str(target), file_id, size, status, token, now, expires, message),
    )
    conn.commit()
    return cur.lastrowid


def _finish(conn, operation_id, status, message, now) -> None:
    conn.execute(
        "UPDATE operation_log SET status = ?, message = ?, executed_at = ? "
        "WHERE operation_id = ?",
        (status, message, now, operation_id),
    )
    conn.commit()


def _set_index_path(conn, file_id: int, new_path: str) -> None:
    # a stale 'missing' record may still hold this path (the column is UNIQUE)
    conn.execute(
        "UPDATE files SET current_path = current_path || '#stale-' || file_id "
        "WHERE current_path = ? AND file_id != ? AND status = 'missing'",
        (new_path, file_id),
    )
    conn.execute("UPDATE files SET current_path = ? WHERE file_id = ?", (new_path, file_id))
    conn.commit()


def _preview(conn, op: str, file_id: int, destination: str, now) -> Plan:
    ensure_log(conn)
    now = time.time() if now is None else now
    row = conn.execute(
        "SELECT file_id, current_path, name, size FROM files "
        "WHERE file_id = ? AND status = 'active'",
        (file_id,),
    ).fetchone()
    if row is None:
        problems = ["file id not found or file is not active"]
        _log(conn, op, "", destination, file_id, 0, "rejected", None, now, None, "; ".join(problems))
        return Plan(False, op, problems=problems)

    source = Path(row["current_path"])
    roots = enabled_roots(conn)
    problems = check_source(source, roots)
    root = containing_root(source, roots)
    target = Path(destination)

    if root is not None:
        dest_dir = resolve_destination(root, destination)
        problems += check_destination_dir(dest_dir, root)
        target = dest_dir / row["name"]
        if not problems:
            if _same(target, source):
                problems.append("destination is the folder the file is already in")
            elif os.path.lexists(target):
                problems.append("a file with this name already exists at the destination "
                                "(files are never overwritten)")
            elif op == COPY and _free_bytes(dest_dir) < row["size"] * 2:
                problems.append("not enough free disk space")

    if problems:
        _log(conn, op, source, target, file_id, row["size"], "rejected", None, now, None,
             "; ".join(problems))
        return Plan(False, op, source=str(source), target=str(target), problems=problems)

    token = secrets.token_urlsafe(16)
    expires = now + TOKEN_TTL_SECONDS
    op_id = _log(conn, op, source, target, file_id, row["size"], "planned", token, now, expires)
    return Plan(True, op, op_id, token, str(source), str(target), row["size"], expires)


def preview_move(conn, file_id: int, destination: str, now=None) -> Plan:
    """Build a move plan. Changes nothing on disk."""
    return _preview(conn, MOVE, file_id, destination, now)


def preview_copy(conn, file_id: int, destination: str, now=None) -> Plan:
    """Build a copy plan. Changes nothing on disk."""
    return _preview(conn, COPY, file_id, destination, now)


def execute(conn, token: str, now=None) -> Result:
    """Run a previously previewed plan. The token is single-use and short-lived,
    and every safety check is repeated because the disk may have changed."""
    ensure_log(conn)
    now = time.time() if now is None else now
    row = conn.execute("SELECT * FROM operation_log WHERE token = ?", (token,)).fetchone()
    if row is None:
        return Result(False, "unknown approval token")
    op_id = row["operation_id"]
    if row["status"] != "planned":
        return Result(False, "this approval token was already used or is no longer valid", op_id)
    if row["op_type"] not in (MOVE, COPY):
        return Result(False, "this token belongs to a different kind of operation", op_id)
    if now > row["expires_at"]:
        _finish(conn, op_id, "expired", "approval token expired", now)
        return Result(False, "approval token expired; create a new preview", op_id)

    source, target = Path(row["source"]), Path(row["destination"])
    roots = enabled_roots(conn)
    problems = check_source(source, roots)
    root = containing_root(source, roots)
    if root is None:
        problems.append("source is outside the indexed roots")
    else:
        problems += check_destination_dir(target.parent, root)
    if os.path.lexists(target):
        problems.append("a file with this name already exists at the destination")
    if not problems and source.stat().st_size != row["size"]:
        problems.append("the file changed since the preview")
    if problems:
        message = "; ".join(problems)
        _finish(conn, op_id, "failed", message, now)
        return Result(False, message, op_id)

    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        if row["op_type"] == MOVE:
            shutil.move(str(source), str(target))
            _set_index_path(conn, row["file_id"], str(target))
        else:
            shutil.copy2(str(source), str(target))
    except OSError as exc:
        _finish(conn, op_id, "failed", f"OS error: {exc}", now)
        return Result(False, f"OS error: {exc}", op_id)

    _finish(conn, op_id, "done", "ok", now)
    return Result(True, f"{row['op_type'].lower()} completed: {target}", op_id)


def undo(conn, operation_id: int, now=None) -> Result:
    """Reverse a completed move. A copy is never deleted automatically."""
    ensure_log(conn)
    now = time.time() if now is None else now
    row = conn.execute(
        "SELECT * FROM operation_log WHERE operation_id = ?", (operation_id,)
    ).fetchone()
    if row is None:
        return Result(False, "unknown operation id")
    if row["status"] != "done":
        return Result(False, f"only completed operations can be undone (status: {row['status']})",
                      operation_id)
    if row["op_type"] == "CREATE":
        return Result(False, "this is a create operation; use undo_create", operation_id)
    if row["op_type"] == "DELETE":
        return Result(False, "deleted files are in the Recycle Bin; restore them from there",
                      operation_id)
    if row["op_type"] == COPY:
        return Result(False, f"copies are not removed automatically. The copy is at "
                             f"{row['destination']}; delete it yourself if you do not want it",
                      operation_id)

    original, current = Path(row["source"]), Path(row["destination"])
    roots = enabled_roots(conn)
    problems = check_source(current, roots)
    root = containing_root(current, roots)
    if not problems:
        if current.stat().st_size != row["size"]:
            problems.append("the file changed since it was moved")
        if os.path.lexists(original):
            problems.append("the original location is occupied")
        if root is None or not is_within(original.parent, root):
            problems.append("the original location is outside the allowed root")
    if problems:
        return Result(False, "cannot undo: " + "; ".join(problems), operation_id)

    try:
        original.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(current), str(original))
        _set_index_path(conn, row["file_id"], str(original))
    except OSError as exc:
        return Result(False, f"OS error: {exc}", operation_id)

    conn.execute(
        "UPDATE operation_log SET status = 'undone', undone_at = ? WHERE operation_id = ?",
        (now, operation_id),
    )
    conn.commit()
    return Result(True, f"moved back to {original}", operation_id)


def recent_operations(conn, limit: int = 20) -> list[dict]:
    ensure_log(conn)
    rows = conn.execute(
        "SELECT operation_id, op_type, source, destination, status, message "
        "FROM operation_log ORDER BY operation_id DESC LIMIT ?",
        (limit,),
    ).fetchall()
    return [dict(r) for r in rows]
