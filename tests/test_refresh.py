from khujifs.indexing.refresh import refresh
from khujifs.indexing.scanner import scan_root
from khujifs.memory.db import connect
from khujifs.retrieval.keyword import search_keyword


def test_new_files_are_found_without_a_manual_scan(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    (root / "a.txt").write_text("hello world", encoding="utf-8")
    conn = connect(tmp_path / "t.db")
    scan_root(conn, str(root))  # the folder is told once

    (root / "b.txt").write_text("brand new battery note", encoding="utf-8")
    stats = refresh(conn, tmp_path / "t.db")

    assert stats["added"] == 1
    assert search_keyword(conn, "battery")[0]["name"] == "b.txt"


def test_removed_files_are_marked_missing(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    (root / "a.txt").write_text("hello", encoding="utf-8")
    conn = connect(tmp_path / "t.db")
    scan_root(conn, str(root))
    (root / "a.txt").unlink()
    assert refresh(conn)["missing"] == 1
    assert search_keyword(conn, "hello") == []


def test_missing_root_folder_is_skipped(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    conn = connect(tmp_path / "t.db")
    scan_root(conn, str(root))
    root.rmdir()
    assert refresh(conn)["skipped_roots"] == 1


def test_disabled_root_is_not_scanned(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    conn = connect(tmp_path / "t.db")
    scan_root(conn, str(root))
    conn.execute("UPDATE index_roots SET enabled = 0")
    conn.commit()
    (root / "new.txt").write_text("x", encoding="utf-8")
    assert refresh(conn)["roots"] == 0
