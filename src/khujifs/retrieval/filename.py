from pathlib import PurePath

from khujifs.retrieval.keyword import _tokenize


def _like(token: str) -> str:
    """Build a LIKE pattern that matches the token literally."""
    escaped = token.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _rank(name: str, query: str, tokens: list[str]) -> float:
    lowered = name.lower()
    stem = PurePath(name).stem.lower()
    if lowered == query:
        score = 100.0
    elif stem == query:
        score = 90.0
    elif lowered.startswith(tokens[0]):
        score = 70.0
    else:
        score = 50.0
    # among equal matches prefer shorter names (less unrelated text)
    return score - len(name) / 1000.0


def search_filename(conn, query: str, limit: int = 10) -> list[dict]:
    """Find active files whose name (or, as a fallback, path) contains every query word."""
    query = query.strip().lower()
    tokens = [t.lower() for t in _tokenize(query)]
    if not tokens:
        return []

    def run(column: str):
        where = " AND ".join(f"lower({column}) LIKE ? ESCAPE '\\'" for _ in tokens)
        return conn.execute(
            "SELECT file_id, current_path, name FROM files "
            f"WHERE status = 'active' AND {where}",
            [_like(t) for t in tokens],
        ).fetchall()

    rows = run("name")
    by_name = True
    if not rows:
        rows, by_name = run("current_path"), False

    results = [
        {
            "file_id": r["file_id"],
            "path": r["current_path"],
            "name": r["name"],
            "snippet": "",
            "score": _rank(r["name"], query, tokens) if by_name else 10.0,
        }
        for r in rows
    ]
    results.sort(key=lambda r: (-r["score"], r["path"]))

    # a full file name (or a full name without extension) is a precise request:
    # return only the exact matches and hide look-alikes such as doc340 for doc34
    exact = [r for r in results if r["name"].lower() == query]
    if exact:
        return exact[:limit]
    return results[:limit]
