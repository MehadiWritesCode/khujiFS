import re
from pathlib import Path

import faiss
import numpy as np


def index_db_tag(db_path) -> str | None:
    """Name tag that keeps indexes of different databases apart.
    khujifs.db (the benchmark database) keeps the legacy index name."""
    name = Path(db_path).name
    return None if name == "khujifs.db" else Path(db_path).stem


def index_path_for(model_name: str, base: str = "indexes", db_name: str | None = None) -> Path:
    """One FAISS file per embedding model and database."""
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", model_name)
    if db_name:
        safe_db = re.sub(r"[^A-Za-z0-9_.-]+", "_", db_name)
        return Path(base) / f"{safe_db}__{safe}.faiss"
    return Path(base) / f"{safe}.faiss"


def build_index(conn, embedder, index_path: Path, batch_size: int = 32) -> int:
    """Embed every chunk of active files and save a FAISS index. Returns chunk count."""
    rows = conn.execute(
        "SELECT c.chunk_id, c.text FROM chunks c "
        "JOIN files f ON f.file_id = c.file_id "
        "WHERE f.status = 'active' ORDER BY c.chunk_id"
    ).fetchall()
    if not rows:
        raise ValueError("No chunks to embed. Run scan.py and index.py first.")

    ids = np.array([r["chunk_id"] for r in rows], dtype=np.int64)
    vectors = embedder.encode_documents([r["text"] for r in rows], batch_size)

    # inner product on normalised vectors = cosine similarity; ids are chunk_id values
    index = faiss.IndexIDMap(faiss.IndexFlatIP(vectors.shape[1]))
    index.add_with_ids(vectors, ids)

    index_path.parent.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(index_path))
    return len(rows)


def load_index(index_path: Path):
    return faiss.read_index(str(index_path))


def search_dense(conn, index, embedder, query: str, limit: int = 10) -> list[dict]:
    """Nearest-neighbour search over chunks. Returns the best chunk per file."""
    if not query.strip() or index.ntotal == 0:
        return []

    k = min(limit * 5, index.ntotal)
    scores, ids = index.search(embedder.encode_queries([query]), k)
    ranked = [(int(i), float(s)) for i, s in zip(ids[0], scores[0]) if i != -1]
    if not ranked:
        return []

    placeholders = ",".join("?" * len(ranked))
    rows = conn.execute(
        "SELECT c.chunk_id, c.text, f.file_id, f.current_path, f.name "
        "FROM chunks c JOIN files f ON f.file_id = c.file_id "
        f"WHERE c.chunk_id IN ({placeholders}) AND f.status = 'active'",
        [chunk_id for chunk_id, _ in ranked],
    ).fetchall()
    by_chunk = {r["chunk_id"]: r for r in rows}

    results, seen = [], set()
    for chunk_id, score in ranked:
        row = by_chunk.get(chunk_id)  # missing if the chunk is stale or the file is gone
        if row is None or row["file_id"] in seen:
            continue
        seen.add(row["file_id"])
        results.append(
            {
                "file_id": row["file_id"],
                "path": row["current_path"],
                "name": row["name"],
                "snippet": row["text"][:120],
                "score": score,
            }
        )
        if len(results) >= limit:
            break
    return results
