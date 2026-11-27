import zlib

import numpy as np

from khujifs.chat.searcher import HYBRID_MODEL, SearchEngine
from khujifs.indexing.indexer import index_content
from khujifs.indexing.scanner import scan_root
from khujifs.memory.db import connect
from khujifs.retrieval.dense import index_path_for
from khujifs.retrieval.keyword import _tokenize


class FakeEmbedder:
    """Deterministic hashing embedder, so tests need no model download."""

    dim = 64

    def _vec(self, text):
        v = np.zeros(self.dim, dtype="float32")
        for token in _tokenize(text.lower()):
            v[zlib.crc32(token.encode("utf-8")) % self.dim] += 1.0
        norm = np.linalg.norm(v)
        return v / norm if norm else v

    def encode_documents(self, texts, batch_size=32):
        return np.stack([self._vec(t) for t in texts])

    def encode_queries(self, texts, batch_size=32):
        return np.stack([self._vec(t) for t in texts])


class BrokenEmbedder:
    def encode_documents(self, texts, batch_size=32):
        raise RuntimeError("no network")


def build(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    (root / "a.txt").write_text("hello world", encoding="utf-8")
    conn = connect(tmp_path / "t.db")
    scan_root(conn, str(root))
    index_content(conn)
    return root, conn


def engine(conn, tmp_path, **kw):
    return SearchEngine(conn, "hybrid", db_name="t", index_dir=str(tmp_path / "idx"), **kw)


def test_missing_index_is_built_when_auto_build_is_on(tmp_path):
    _, conn = build(tmp_path)
    e = engine(conn, tmp_path, auto_build=True, embedder=FakeEmbedder())
    assert e.mode == "hybrid"
    assert "rebuilt" in e.note
    assert index_path_for(HYBRID_MODEL, str(tmp_path / "idx"), "t").exists()
    assert e.for_connection(conn)("hello")[0]["name"] == "a.txt"


def test_without_auto_build_a_missing_index_falls_back(tmp_path):
    _, conn = build(tmp_path)
    e = engine(conn, tmp_path, embedder=FakeEmbedder())
    assert e.mode == "keyword"
    assert "--auto-build" in e.note


def test_new_file_triggers_a_rebuild_and_becomes_findable(tmp_path):
    root, conn = build(tmp_path)
    engine(conn, tmp_path, auto_build=True, embedder=FakeEmbedder())
    (root / "b.txt").write_text("zebrafish battery note", encoding="utf-8")
    scan_root(conn, str(root))
    index_content(conn)
    e = engine(conn, tmp_path, auto_build=True, embedder=FakeEmbedder())
    assert e.mode == "hybrid" and "rebuilt" in e.note
    names = [r["name"] for r in e.for_connection(conn)("zebrafish battery")]
    assert names[0] == "b.txt"


def test_up_to_date_index_is_not_rebuilt(tmp_path):
    _, conn = build(tmp_path)
    engine(conn, tmp_path, auto_build=True, embedder=FakeEmbedder())
    e = engine(conn, tmp_path, auto_build=True, embedder=FakeEmbedder())
    assert e.mode == "hybrid"
    assert "rebuilt" not in e.note


def test_build_failure_falls_back_to_keyword(tmp_path):
    _, conn = build(tmp_path)
    e = engine(conn, tmp_path, auto_build=True, embedder=BrokenEmbedder())
    assert e.mode == "keyword"
    assert "could not build" in e.note
    assert e.for_connection(conn)("hello")[0]["name"] == "a.txt"


def test_empty_database_does_not_try_to_build(tmp_path):
    conn = connect(tmp_path / "t.db")
    e = engine(conn, tmp_path, auto_build=True, embedder=FakeEmbedder())
    assert e.mode == "keyword"
    assert "nothing to embed" in e.note
