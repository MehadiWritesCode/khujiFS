from khujifs.indexing.chunker import chunk_text
from khujifs.indexing.indexer import index_content
from khujifs.indexing.scanner import scan_root
from khujifs.memory.db import connect
from khujifs.retrieval.keyword import _tokenize, search_keyword


def build(tmp_path):
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "a.txt").write_text(
        "Malware analysis covers static and dynamic techniques.", encoding="utf-8"
    )
    (docs / "b.md").write_text(
        "Next.js is a React framework for web development.", encoding="utf-8"
    )
    (docs / "c.txt").write_text("আমাদের দেশের নদী অনেক সুন্দর।", encoding="utf-8")
    conn = connect(tmp_path / "test.db")
    scan_root(conn, str(docs))
    index_content(conn)
    return docs, conn


def test_chunker_overlap_and_limits():
    text = "word " * 500
    chunks = chunk_text(text, size=200, overlap=50)
    assert len(chunks) > 1
    assert all(len(c) <= 200 for c in chunks)


def test_chunker_empty_text():
    assert chunk_text("   \n  ") == []


def test_keyword_search_finds_english(tmp_path):
    _, conn = build(tmp_path)
    results = search_keyword(conn, "malware")
    assert [r["name"] for r in results] == ["a.txt"]
    assert "[" in results[0]["snippet"]


def test_keyword_search_finds_bangla(tmp_path):
    _, conn = build(tmp_path)
    results = search_keyword(conn, "নদী")
    assert [r["name"] for r in results] == ["c.txt"]


def test_reindex_skips_unchanged(tmp_path):
    _, conn = build(tmp_path)
    stats = index_content(conn)
    assert stats["indexed"] == 0
    assert stats["skipped_unchanged"] == 3


def test_missing_file_is_removed_from_search(tmp_path):
    docs, conn = build(tmp_path)
    (docs / "a.txt").unlink()
    scan_root(conn, str(docs))
    index_content(conn)
    assert search_keyword(conn, "malware") == []


def test_bangla_word_is_not_split_into_letters(tmp_path):
    _, conn = build(tmp_path)
    results = search_keyword(conn, "নদী")
    # the whole word must be highlighted, not individual letters
    assert "[নদী]" in results[0]["snippet"]


def test_bangla_inflected_form_is_a_different_token(tmp_path):
    _, conn = build(tmp_path)
    # the file contains "নদী" only, so "নদীর" must not match it
    assert search_keyword(conn, "নদীর") == []


def test_query_tokenizer_keeps_bangla_words_whole():
    assert _tokenize("শিক্ষার গুরুত্ব") == ["শিক্ষার", "গুরুত্ব"]


def test_query_tokenizer_handles_mixed_text():
    assert _tokenize("malware বিশ্লেষণ pdf") == ["malware", "বিশ্লেষণ", "pdf"]
