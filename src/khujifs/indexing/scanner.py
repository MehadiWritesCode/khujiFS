import os
import time
from pathlib import Path

from khujifs.memory.db import add_root

EXCLUDED_DIRS = {".git", ".venv", "node_modules", "__pycache__", "$RECYCLE.BIN"}
EXCLUDED_FILES = {"desktop.ini", "thumbs.db", ".ds_store"}
MAX_FILE_SIZE = 500 * 1024 * 1024  # skip files larger than 500 MB


def scan_root(conn, root_path: str, exclude_paths=None) -> dict:
    root = Path(root_path).resolve()
    if not root.is_dir():
        raise ValueError(f"Not a directory: {root}")

    # absolute paths that must never be indexed (for example the database file)
    excluded = {str(Path(p).resolve()) for p in (exclude_paths or [])}

    root_id = add_root(conn, str(root))
    stats = {"added": 0, "updated": 0, "unchanged": 0, "missing": 0, "skipped": 0}
    seen_paths = set()

    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        # prune excluded directories in place so os.walk does not descend into them
        dirnames[:] = [d for d in dirnames if d not in EXCLUDED_DIRS]

        for filename in filenames:
            if filename.lower() in EXCLUDED_FILES:
                continue

            full = Path(dirpath) / filename
            if str(full) in excluded:
                continue

            try:
                if full.is_symlink():
                    stats["skipped"] += 1
                    continue
                st = full.stat()
            except OSError:
                # permission denied, broken path, etc.
                stats["skipped"] += 1
                continue

            if st.st_size > MAX_FILE_SIZE:
                stats["skipped"] += 1
                continue

            path_str = str(full)
            seen_paths.add(path_str)
            ext = full.suffix.lower().lstrip(".")

            row = conn.execute(
                "SELECT file_id, size, modified_at, status FROM files "
                "WHERE current_path = ?",
                (path_str,),
            ).fetchone()

            if row is None:
                conn.execute(
                    "INSERT INTO files(root_id, current_path, name, extension, "
                    "size, modified_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (root_id, path_str, filename, ext, st.st_size, st.st_mtime),
                )
                stats["added"] += 1
            elif (
                row["size"] != st.st_size
                or row["modified_at"] != st.st_mtime
                or row["status"] != "active"
            ):
                conn.execute(
                    "UPDATE files SET size = ?, modified_at = ?, status = 'active' "
                    "WHERE file_id = ?",
                    (st.st_size, st.st_mtime, row["file_id"]),
                )
                stats["updated"] += 1
            else:
                stats["unchanged"] += 1

    # files that were indexed before but no longer exist:
    # keep the record and mark it as missing instead of deleting it
    existing = conn.execute(
        "SELECT file_id, current_path FROM files "
        "WHERE root_id = ? AND status = 'active'",
        (root_id,),
    ).fetchall()
    for row in existing:
        if row["current_path"] not in seen_paths:
            conn.execute(
                "UPDATE files SET status = 'missing' WHERE file_id = ?",
                (row["file_id"],),
            )
            stats["missing"] += 1

    conn.execute(
        "UPDATE index_roots SET last_scan = ? WHERE root_id = ?",
        (time.strftime("%Y-%m-%d %H:%M:%S"), root_id),
    )
    conn.commit()
    return stats
