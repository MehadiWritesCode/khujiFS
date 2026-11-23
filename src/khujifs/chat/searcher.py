from pathlib import Path

from khujifs.nlp.langid import build_detector, make_auto_transform
from khujifs.retrieval.dense import index_path_for, load_index
from khujifs.retrieval.embedder import DEFAULT_MODEL
from khujifs.retrieval.hybrid import search_hybrid
from khujifs.retrieval.keyword import search_keyword

HYBRID_MODEL = "intfloat/multilingual-e5-small"


def _keyword(conn):
    return lambda query: search_keyword(conn, query, limit=10)


def build_search(conn, mode: str = "keyword", file_language=None, index_dir: str = "indexes"):
    """Return (search_function, note). Falls back to keyword search when the
    embedding index is missing, so the chat and UI never break."""
    if mode != "hybrid":
        return _keyword(conn), "keyword search"

    path = index_path_for(HYBRID_MODEL, index_dir)
    if not path.exists():
        return _keyword(conn), (f"hybrid search needs {path}; using keyword search. "
                                f"Run build_embeddings.py for this database first")

    from khujifs.retrieval.embedder import Embedder

    embedder = Embedder(HYBRID_MODEL)  # the model loads on the first query
    index = load_index(path)
    # without labelled files the detector has nothing to learn from, so skip transliteration
    transform = None
    if file_language:
        transform = make_auto_transform(build_detector(conn, file_language), "expand")

    def search(query: str):
        q = transform(query) if transform else query
        return search_hybrid(conn, index, embedder, q, limit=10)

    return search, "hybrid search (keyword + e5, auto-expand transliteration)"
