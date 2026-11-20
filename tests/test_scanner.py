import os

from khujifs.indexing.scanner import scan_root
from khujifs.memory.db import connect


def make_files(root):
    root.mkdir()
    (root / "a.txt").write_text("hello")
    (root / "sub").mkdir()
    (root / "sub" / "b.pdf").write_bytes(b"%PDF-fake")
    (root / ".git").mkdir()
    (root / ".git" / "config").write_text("ignored")


def setup(tmp_path):
    # keep the database outside the scanned folder so it is not indexed
    docs = tmp_path / "docs"
    make_files(docs)
    conn = connect(tmp_path / "test.db")
    return docs, conn


def test_first_scan_adds_files_and_excludes_git(tmp_path):
    docs, conn = setup(tmp_path)
    stats = scan_root(conn, str(docs))
    assert stats["added"] == 2
    names = {r["name"] for r in conn.execute("SELECT name FROM files")}
    assert names == {"a.txt", "b.pdf"}


def test_rescan_is_unchanged(tmp_path):
    docs, conn = setup(tmp_path)
    scan_root(conn, str(docs))
    stats = scan_root(conn, str(docs))
    assert stats["added"] == 0
    assert stats["unchanged"] == 2


def test_modified_file_is_updated(tmp_path):
    docs, conn = setup(tmp_path)
    scan_root(conn, str(docs))
    f = docs / "a.txt"
    f.write_text("changed content here")
    os.utime(f, (1_900_000_000, 1_900_000_000))
    stats = scan_root(conn, str(docs))
    assert stats["updated"] == 1


def test_deleted_file_marked_missing_not_erased(tmp_path):
    docs, conn = setup(tmp_path)
    scan_root(conn, str(docs))
    (docs / "a.txt").unlink()
    stats = scan_root(conn, str(docs))
    assert stats["missing"] == 1
    row = conn.execute(
        "SELECT status FROM files WHERE name = 'a.txt'"
    ).fetchone()
    assert row["status"] == "missing"
