import os
import secrets
import time
from pathlib import Path

from khujifs.ops.fileops import TOKEN_TTL_SECONDS, Plan, Result, _finish, _log, ensure_log
from khujifs.policy.paths import check_source, enabled_roots

DELETE = "DELETE"
RECYCLE_BIN = "RECYCLE_BIN"
# Conservative cap: very large files may not fit in the Recycle Bin, and the
# behaviour of the OS in that case is not verified here.
MAX_DELETE_BYTES = 100 * 1024 * 1024


def _default_trash(path: str) -> None:
    from send2trash import send2trash

    send2trash(path)


def preview_delete(conn, file_id: int, now=None) -> Plan:
    """Build a delete plan for one file. Changes nothing on disk."""
    ensure_log(conn)
    now = time.time() if now is None else now
    row = conn.execute(
        "SELECT file_id, current_path, size FROM files "
        "WHERE file_id = ? AND status = 'active'",
        (file_id,),
    ).fetchone()
    if row is None:
        problems = ["file id not found or file is not active"]
        _log(conn, DELETE, "", RECYCLE_BIN, file_id, 0, "rejected", None, now, None,
             "; ".join(problems))
        return Plan(False, DELETE, problems=problems)

    source = Path(row["current_path"])
    problems = check_source(source, enabled_roots(conn))
    if not problems and row["size"] > MAX_DELETE_BYTES:
        problems.append("file is too large to delete from here (limit "
                        f"{MAX_DELETE_BYTES // (1024 * 1024)} MB)")

    if problems:
        _log(conn, DELETE, source, RECYCLE_BIN, file_id, row["size"], "rejected", None, now,
             None, "; ".join(problems))
        return Plan(False, DELETE, source=str(source), target=RECYCLE_BIN,
                    size=row["size"], problems=problems)

    token = secrets.token_urlsafe(16)
    expires = now + TOKEN_TTL_SECONDS
    op_id = _log(conn, DELETE, source, RECYCLE_BIN, file_id, row["size"], "planned",
                 token, now, expires)
    return Plan(True, DELETE, op_id, token, str(source), RECYCLE_BIN, row["size"], expires)


def execute_delete(conn, token: str, now=None, trash=None) -> Result:
    """Send a previewed file to the Recycle Bin. Never deletes permanently.
    The token is single-use and short-lived; all checks are repeated here."""
    ensure_log(conn)
    now = time.time() if now is None else now
    trash = trash or _default_trash

    row = conn.execute("SELECT * FROM operation_log WHERE token = ?", (token,)).fetchone()
    if row is None:
        return Result(False, "unknown approval token")
    op_id = row["operation_id"]
    if row["op_type"] != DELETE:
        return Result(False, "this token belongs to a different kind of operation", op_id)
    if row["status"] != "planned":
        return Result(False, "this approval token was already used or is no longer valid", op_id)
    if now > row["expires_at"]:
        _finish(conn, op_id, "expired", "approval token expired", now)
        return Result(False, "approval token expired; create a new preview", op_id)

    source = Path(row["source"])
    problems = check_source(source, enabled_roots(conn))
    if not problems and row["size"] > MAX_DELETE_BYTES:
        problems.append("file is too large to delete from here")
    if not problems and source.stat().st_size != row["size"]:
        problems.append("the file changed since the preview")
    if problems:
        message = "; ".join(problems)
        _finish(conn, op_id, "failed", message, now)
        return Result(False, message, op_id)

    try:
        trash(str(source))
    except Exception as exc:  # the trash library raises several different error types
        _finish(conn, op_id, "failed", f"could not move to Recycle Bin: {exc}", now)
        return Result(False, f"could not move to Recycle Bin: {exc}", op_id)

    if os.path.lexists(source):
        _finish(conn, op_id, "failed", "file still exists after the delete call", now)
        return Result(False, "file still exists after the delete call", op_id)

    conn.execute("UPDATE files SET status = 'deleted' WHERE file_id = ?", (row["file_id"],))
    conn.commit()
    _finish(conn, op_id, "done", "sent to Recycle Bin", now)
    return Result(True, f"sent to Recycle Bin: {source}. Restore it from the Recycle Bin "
                        "if this was a mistake", op_id)
