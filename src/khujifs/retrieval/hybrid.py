from khujifs.retrieval.dense import search_dense
from khujifs.retrieval.keyword import search_keyword

RRF_K = 60  # standard RRF constant; larger values flatten the rank differences


def rrf_fuse(rankings: list[list[dict]], k: int = RRF_K, limit: int = 10) -> list[dict]:
    """Reciprocal Rank Fusion over several ranked result lists.

    Only ranks are used, never raw scores, so BM25 and cosine similarity
    do not need to be put on the same scale.
    """
    scores: dict[int, float] = {}
    first_seen: dict[int, dict] = {}
    order: dict[int, int] = {}

    for ranking in rankings:
        for rank, item in enumerate(ranking, start=1):
            fid = item["file_id"]
            scores[fid] = scores.get(fid, 0.0) + 1.0 / (k + rank)
            if fid not in first_seen:
                first_seen[fid] = item  # earlier lists win, so keyword snippets are kept
                order[fid] = len(order)

    fused = sorted(scores, key=lambda fid: (-scores[fid], order[fid]))
    return [{**first_seen[fid], "score": scores[fid]} for fid in fused[:limit]]


def search_hybrid(
    conn, index, embedder, query: str, limit: int = 10, pool: int = 30
) -> list[dict]:
    """Fuse keyword and dense results. `pool` is how deep each list is read."""
    keyword = search_keyword(conn, query, limit=pool)
    dense = search_dense(conn, index, embedder, query, limit=pool)
    return rrf_fuse([keyword, dense], limit=limit)
