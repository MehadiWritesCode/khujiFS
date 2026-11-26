import os
from pathlib import Path

from khujifs.indexing.indexer import index_content
from khujifs.indexing.scanner import scan_root


def refresh(conn, db_path=None) -> dict:
    """Rescan every enabled root, then read text from new or changed files.
    Roots whose folder no longer exists are skipped, not removed."""
    exclude = [db_path] if db_path else []
    totals = {"roots": 0, "added": 0, "updated": 0, "missing": 0, "skipped_roots": 0}
    roots = conn.execute("SELECT path FROM index_roots WHERE enabled = 1").fetchall()
    for row in roots:
        if not os.path.isdir(row["path"]):
            totals["skipped_roots"] += 1
            continue
        stats = scan_root(conn, row["path"], exclude_paths=exclude)
        totals["roots"] += 1
        for key in ("added", "updated", "missing"):
            totals[key] += stats[key]
    totals["text"] = index_content(conn)
    return totals
