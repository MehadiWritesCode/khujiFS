import zlib

import numpy as np

from khujifs.indexing.indexer import index_content
from khujifs.indexing.scanner import scan_root
from khujifs.memory.db import connect
from khujifs.retrieval.dense import build_index, index_path_for, load_index, search_dense
from khujifs.retrieval.keyword import _tokenize


class FakeEmbedder:
    """Deterministic bag-of-words hashing embedder, so tests need no model download."""

    dim = 64

    def _vec(self, text: str) -> np.ndarray:
        v = np.zeros(self.dim, dtype="float32")
        for token in _tokenize(text.lower()):
            v[zlib.crc32(token.encode("utf-8")) % self.dim] += 1.0
        norm = np.linalg.norm(v)
        return v / norm if norm else v

    def encode_documents(self, texts, batch_size=32):
        return np.stack([self._vec(t) for t in texts])

    def encode_queries(self, texts, batch_size=32):
        return np.stack([self._vec(t) for t in texts])


def build(tmp_path):
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "a.txt").write_text("malware analysis static dynamic techniques", encoding="utf-8")
    (docs / "b.txt").write_text("cooking khichuri recipe rice lentils", encoding="utf-8")
    conn = connect(tmp_path / "test.db")
    scan_root(conn, str(docs))
    index_content(conn)
    path = tmp_path / "idx" / "fake.faiss"
    count = build_index(conn, FakeEmbedder(), path)
    return docs, conn, path, count


def test_index_path_is_filesystem_safe():
    path = index_path_for("intfloat/multilingual-e5-small")
    assert "/" not in path.name and "\\" not in path.name
    assert path.suffix == ".faiss"


def test_dense_search_ranks_the_matching_file_first(tmp_path):
    _, conn, path, count = build(tmp_path)
    assert count == 2
    results = search_dense(conn, load_index(path), FakeEmbedder(), "malware analysis")
    assert results[0]["name"] == "a.txt"


def test_dense_search_skips_files_that_are_gone(tmp_path):
    docs, conn, path, _ = build(tmp_path)
    (docs / "a.txt").unlink()
    scan_root(conn, str(docs))
    index_content(conn)  # chunks of the missing file are deleted
    # the FAISS index is now stale; results must still not include the missing file
    results = search_dense(conn, load_index(path), FakeEmbedder(), "malware analysis")
    assert all(r["name"] != "a.txt" for r in results)


def test_empty_query_returns_nothing(tmp_path):
    _, conn, path, _ = build(tmp_path)
    assert search_dense(conn, load_index(path), FakeEmbedder(), "   ") == []
