import csv
from pathlib import Path

from khujifs.nlp.langid import build_detector, make_auto_transform
from khujifs.retrieval.dense import index_path_for, load_index
from khujifs.retrieval.hybrid import search_hybrid
from khujifs.retrieval.keyword import search_keyword

HYBRID_MODEL = "intfloat/multilingual-e5-small"
MANIFEST_PATH = Path("datasets/benchmark/corpus_manifest.csv")


def load_file_language(path=MANIFEST_PATH) -> dict[str, str]:
    """File name -> language from the benchmark manifest (empty if it is missing)."""
    path = Path(path)
    if not path.exists():
        return {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        return {row["file"]: row["language"] for row in csv.DictReader(f)}


def _active_chunk_count(conn) -> int:
    return conn.execute(
        "SELECT COUNT(*) FROM chunks c JOIN files f ON f.file_id = c.file_id "
        "WHERE f.status = 'active'"
    ).fetchone()[0]


class SearchEngine:
    """Loads the embedding model and FAISS index once. Each request then calls
    for_connection() with its own sqlite connection (connections must not be shared
    between threads, the model and index can be). Falls back to keyword search
    whenever hybrid search cannot be trusted."""

    def __init__(self, conn, mode: str = "keyword", file_language=None,
                 db_name: str | None = None, index_dir: str = "indexes"):
        self.mode = "keyword"
        self.note = "keyword search"
        self._embedder = None
        self._index = None
        self._transform = None
        if mode != "hybrid":
            return

        path = index_path_for(HYBRID_MODEL, index_dir, db_name)
        if not path.exists():
            self.note = (f"hybrid search needs {path}; using keyword search. "
                         "Build it with: python scripts\\build_embeddings.py --db <this database>")
            return

        index = load_index(path)
        if index.ntotal != _active_chunk_count(conn):
            self.note = (f"{path.name} does not match this database (out of date); "
                         "using keyword search. Rebuild it with build_embeddings.py")
            return

        from khujifs.retrieval.embedder import Embedder

        self._embedder = Embedder(HYBRID_MODEL)  # the model itself loads on the first query
        self._index = index
        self.mode = "hybrid"

        detector = build_detector(conn, file_language) if file_language else None
        trained = detector is not None and all(
            detector.totals.get(label, 0) > 0 for label in ("english", "banglish")
        )
        if trained:
            self._transform = make_auto_transform(detector, "expand")
            self.note = "hybrid search (keyword + e5, auto-expand transliteration)"
        else:
            self.note = ("hybrid search (keyword + e5, no transliteration: "
                         "no labelled English/Banglish files to train the detector)")

    def for_connection(self, conn):
        """Return search(query) -> results, bound to this connection."""
        if self.mode != "hybrid":
            return lambda query: search_keyword(conn, query, limit=10)

        def search(query: str):
            q = self._transform(query) if self._transform else query
            return search_hybrid(conn, self._index, self._embedder, q, limit=10)

        return search


def build_search(conn, mode: str = "keyword", file_language=None,
                 index_dir: str = "indexes", db_name: str | None = None):
    """Return (search_function, note). Convenience wrapper for single-threaded use."""
    engine = SearchEngine(conn, mode, file_language, db_name, index_dir)
    return engine.for_connection(conn), engine.note
