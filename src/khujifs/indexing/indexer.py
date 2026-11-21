from khujifs.indexing.chunker import chunk_text
from khujifs.indexing.extractors import SUPPORTED_EXTENSIONS, extract_text


def _delete_chunks(conn, file_id: int) -> None:
    # the AFTER DELETE trigger keeps the FTS table in sync
    conn.execute("DELETE FROM chunks WHERE file_id = ?", (file_id,))


def index_content(conn) -> dict:
    """Extract and chunk text for active files that are new or changed."""
    stats = {"indexed": 0, "skipped_unchanged": 0, "empty": 0, "removed": 0}

    # drop chunks of files that are no longer active
    gone = conn.execute(
        "SELECT file_id FROM files WHERE status != 'active' "
        "AND file_id IN (SELECT DISTINCT file_id FROM chunks)"
    ).fetchall()
    for row in gone:
        _delete_chunks(conn, row["file_id"])
        stats["removed"] += 1

    placeholders = ",".join("?" * len(SUPPORTED_EXTENSIONS))
    rows = conn.execute(
        "SELECT file_id, current_path, modified_at, indexed_mtime FROM files "
        f"WHERE status = 'active' AND extension IN ({placeholders})",
        tuple(SUPPORTED_EXTENSIONS),
    ).fetchall()

    for row in rows:
        if row["indexed_mtime"] == row["modified_at"]:
            stats["skipped_unchanged"] += 1
            continue

        _delete_chunks(conn, row["file_id"])
        pieces = chunk_text(extract_text(row["current_path"]))
        for i, piece in enumerate(pieces):
            conn.execute(
                "INSERT INTO chunks(file_id, chunk_index, text) VALUES (?, ?, ?)",
                (row["file_id"], i, piece),
            )
        conn.execute(
            "UPDATE files SET indexed_mtime = ? WHERE file_id = ?",
            (row["modified_at"], row["file_id"]),
        )
        if pieces:
            stats["indexed"] += 1
        else:
            stats["empty"] += 1

    conn.commit()
    return stats
