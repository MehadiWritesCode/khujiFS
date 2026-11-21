import unicodedata


def _tokenize(query: str) -> list[str]:
    """Split text into words, keeping combining marks (Bangla vowel signs) inside words."""
    terms, current = [], []
    for ch in query:
        cat = unicodedata.category(ch)
        # letters, numbers and combining marks belong to a word
        if cat[0] in ("L", "N") or cat in ("Mn", "Mc"):
            current.append(ch)
        else:
            if current:
                terms.append("".join(current))
                current = []
    if current:
        terms.append("".join(current))
    return terms


def _to_fts_query(query: str) -> str:
    """Turn free text into a safe FTS5 query (OR of quoted terms)."""
    terms = _tokenize(query)
    if not terms:
        return ""
    return " OR ".join(f'"{t}"' for t in terms)


def search_keyword(conn, query: str, limit: int = 10) -> list[dict]:
    """BM25 keyword search over chunks. Returns the best chunk per file."""
    fts_query = _to_fts_query(query)
    if not fts_query:
        return []

    rows = conn.execute(
        """
        SELECT f.file_id, f.current_path, f.name,
               snippet(chunks_fts, 0, '[', ']', ' ... ', 12) AS snippet,
               bm25(chunks_fts) AS score
        FROM chunks_fts
        JOIN chunks c ON c.chunk_id = chunks_fts.rowid
        JOIN files f ON f.file_id = c.file_id
        WHERE chunks_fts MATCH ? AND f.status = 'active'
        ORDER BY score
        LIMIT ?
        """,
        (fts_query, limit * 5),
    ).fetchall()

    # keep only the best-scoring chunk for each file
    results, seen = [], set()
    for r in rows:
        if r["file_id"] in seen:
            continue
        seen.add(r["file_id"])
        results.append(
            {
                "file_id": r["file_id"],
                "path": r["current_path"],
                "name": r["name"],
                "snippet": r["snippet"],
                "score": r["score"],
            }
        )
        if len(results) >= limit:
            break
    return results
