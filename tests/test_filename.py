from khujifs.indexing.scanner import scan_root
from khujifs.memory.db import connect
from khujifs.retrieval.filename import search_filename


def build(tmp_path):
    docs = tmp_path / "docs"
    (docs / "reports").mkdir(parents=True)
    (docs / "doc34.txt").write_text("a", encoding="utf-8")
    (docs / "doc340.txt").write_text("b", encoding="utf-8")
    (docs / "reports" / "summary.pdf").write_bytes(b"%PDF-fake")
    (docs / "রিপোর্ট.txt").write_text("c", encoding="utf-8")
    conn = connect(tmp_path / "test.db")
    scan_root(conn, str(docs))
    return docs, conn


def names(results):
    return [r["name"] for r in results]


def test_exact_stem_ranks_before_longer_name(tmp_path):
    _, conn = build(tmp_path)
    assert names(search_filename(conn, "doc34")) == ["doc34.txt", "doc340.txt"]


def test_full_filename_matches_only_that_file(tmp_path):
    _, conn = build(tmp_path)
    assert names(search_filename(conn, "doc34.txt")) == ["doc34.txt"]


def test_extension_only_query(tmp_path):
    _, conn = build(tmp_path)
    assert names(search_filename(conn, "pdf")) == ["summary.pdf"]


def test_bangla_file_name(tmp_path):
    _, conn = build(tmp_path)
    assert names(search_filename(conn, "রিপোর্ট")) == ["রিপোর্ট.txt"]


def test_folder_name_fallback(tmp_path):
    _, conn = build(tmp_path)
    assert names(search_filename(conn, "reports")) == ["summary.pdf"]


def test_no_match_and_empty_query(tmp_path):
    _, conn = build(tmp_path)
    assert search_filename(conn, "zzz") == []
    assert search_filename(conn, "   ") == []


def test_missing_files_are_not_returned(tmp_path):
    docs, conn = build(tmp_path)
    (docs / "doc34.txt").unlink()
    scan_root(conn, str(docs))
    assert "doc34.txt" not in names(search_filename(conn, "doc34"))
