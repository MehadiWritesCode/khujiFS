import zlib

import numpy as np

from khujifs.chat.commands import handle_command
from khujifs.chat.searcher import HYBRID_MODEL, SearchEngine, build_search
from khujifs.indexing.indexer import index_content
from khujifs.indexing.scanner import scan_root
from khujifs.memory.db import connect
from khujifs.retrieval.dense import build_index, index_db_tag, index_path_for
from khujifs.retrieval.keyword import _tokenize


class FakeEmbedder:
    """Deterministic bag-of-words hashing embedder, so tests need no model download."""

    dim = 64

    def _vec(self, text):
        v = np.zeros(self.dim, dtype="float32")
        for token in _tokenize(text.lower()):
            v[zlib.crc32(token.encode("utf-8")) % self.dim] += 1.0
        norm = np.linalg.norm(v)
        return v / norm if norm else v

    def encode_documents(self, texts, batch_size=32):
        return np.stack([self._vec(t) for t in texts])


def build(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    (root / "a.txt").write_text("hello world", encoding="utf-8")
    conn = connect(tmp_path / "test.db")
    scan_root(conn, str(root))
    index_content(conn)
    return root, conn


def test_default_is_keyword(tmp_path):
    _, conn = build(tmp_path)
    search, note = build_search(conn, "keyword")
    assert "keyword" in note
    assert search("hello")[0]["name"] == "a.txt"


def test_hybrid_without_an_index_falls_back_to_keyword(tmp_path):
    _, conn = build(tmp_path)
    search, note = build_search(conn, "hybrid", index_dir=str(tmp_path / "no_indexes"))
    assert "using keyword search" in note
    assert search("hello")[0]["name"] == "a.txt"


def test_index_names_are_kept_apart_per_database():
    plain = index_path_for(HYBRID_MODEL, "idx")
    sandbox = index_path_for(HYBRID_MODEL, "idx", "sandbox")
    assert plain != sandbox
    assert sandbox.name.startswith("sandbox__")
    assert index_db_tag("D:/x/khujifs.db") is None  # benchmark index keeps its old name
    assert index_db_tag("D:/x/sandbox.db") == "sandbox"


def test_engine_loads_a_matching_index_once(tmp_path):
    _, conn = build(tmp_path)
    path = index_path_for(HYBRID_MODEL, str(tmp_path / "idx"), "test")
    build_index(conn, FakeEmbedder(), path)
    engine = SearchEngine(conn, "hybrid", db_name="test", index_dir=str(tmp_path / "idx"))
    assert engine.mode == "hybrid"
    assert "no transliteration" in engine.note  # no labelled files, and the note says so


def test_stale_index_falls_back_to_keyword(tmp_path):
    root, conn = build(tmp_path)
    path = index_path_for(HYBRID_MODEL, str(tmp_path / "idx"), "test")
    build_index(conn, FakeEmbedder(), path)
    (root / "b.txt").write_text("another file", encoding="utf-8")
    scan_root(conn, str(root))
    index_content(conn)  # the database now has more chunks than the index
    engine = SearchEngine(conn, "hybrid", db_name="test", index_dir=str(tmp_path / "idx"))
    assert engine.mode == "keyword"
    assert "out of date" in engine.note


def test_custom_search_is_used_for_search_commands(tmp_path):
    _, conn = build(tmp_path)
    fake = lambda q: [{"file_id": 1, "name": "x.txt", "path": "x", "snippet": ""}]
    resp = handle_command(conn, "find hello", search=fake)
    assert resp.results[0]["name"] == "x.txt"


def test_action_targets_ignore_the_custom_search(tmp_path):
    _, conn = build(tmp_path)
    fake = lambda q: [{"file_id": 999, "name": "zzz.txt", "path": "zzz", "snippet": ""}]
    resp = handle_command(conn, "delete a.txt", search=fake)
    assert resp.kind == "preview"
    assert resp.plan.source.endswith("a.txt")
