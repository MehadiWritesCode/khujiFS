import shutil
from pathlib import Path

from khujifs.indexing.indexer import index_content
from khujifs.indexing.scanner import scan_root
from khujifs.memory.db import connect
from khujifs.ops import delete as delete_mod
from khujifs.ops.delete import execute_delete, preview_delete
from khujifs.ops.fileops import TOKEN_TTL_SECONDS, execute, preview_move, undo
from khujifs.retrieval.keyword import search_keyword


def build(tmp_path):
    root = tmp_path / "root"
    (root / "inbox").mkdir(parents=True)
    (root / "inbox" / "a.txt").write_text("hello world", encoding="utf-8")
    conn = connect(tmp_path / "test.db")
    scan_root(conn, str(root))
    index_content(conn)
    fid = conn.execute("SELECT file_id FROM files WHERE name = 'a.txt'").fetchone()["file_id"]
    return root, conn, fid


def fake_trash(tmp_path):
    bin_dir = tmp_path / "fake_bin"
    bin_dir.mkdir(exist_ok=True)

    def trash(path):
        shutil.move(path, str(bin_dir / Path(path).name))

    return trash, bin_dir


def last_status(conn):
    return conn.execute(
        "SELECT status FROM operation_log ORDER BY operation_id DESC"
    ).fetchone()["status"]


def test_preview_changes_nothing(tmp_path):
    root, conn, fid = build(tmp_path)
    plan = preview_delete(conn, fid)
    assert plan.ok and plan.token
    assert (root / "inbox" / "a.txt").exists()


def test_execute_sends_file_to_trash_and_marks_it(tmp_path):
    root, conn, fid = build(tmp_path)
    trash, bin_dir = fake_trash(tmp_path)
    res = execute_delete(conn, preview_delete(conn, fid).token, trash=trash)
    assert res.ok
    assert not (root / "inbox" / "a.txt").exists()
    assert (bin_dir / "a.txt").exists()
    status = conn.execute("SELECT status FROM files WHERE file_id = ?", (fid,)).fetchone()[0]
    assert status == "deleted"
    assert last_status(conn) == "done"


def test_deleted_file_disappears_from_search(tmp_path):
    _, conn, fid = build(tmp_path)
    assert search_keyword(conn, "hello") != []
    trash, _ = fake_trash(tmp_path)
    execute_delete(conn, preview_delete(conn, fid).token, trash=trash)
    assert search_keyword(conn, "hello") == []


def test_token_is_single_use(tmp_path):
    _, conn, fid = build(tmp_path)
    trash, _ = fake_trash(tmp_path)
    token = preview_delete(conn, fid).token
    assert execute_delete(conn, token, trash=trash).ok
    assert not execute_delete(conn, token, trash=trash).ok


def test_unknown_token_is_rejected(tmp_path):
    _, conn, _ = build(tmp_path)
    trash, _ = fake_trash(tmp_path)
    assert not execute_delete(conn, "nope", trash=trash).ok


def test_expired_token_deletes_nothing(tmp_path):
    root, conn, fid = build(tmp_path)
    trash, _ = fake_trash(tmp_path)
    plan = preview_delete(conn, fid, now=1000.0)
    res = execute_delete(conn, plan.token, now=1000.0 + TOKEN_TTL_SECONDS + 1, trash=trash)
    assert not res.ok
    assert (root / "inbox" / "a.txt").exists()
    assert last_status(conn) == "expired"


def test_delete_token_is_refused_by_move_execute(tmp_path):
    root, conn, fid = build(tmp_path)
    token = preview_delete(conn, fid).token
    assert not execute(conn, token).ok
    assert (root / "inbox" / "a.txt").exists()


def test_move_token_is_refused_by_delete_execute(tmp_path):
    root, conn, fid = build(tmp_path)
    trash, bin_dir = fake_trash(tmp_path)
    token = preview_move(conn, fid, "archive").token
    assert not execute_delete(conn, token, trash=trash).ok
    assert (root / "inbox" / "a.txt").exists()
    assert list(bin_dir.iterdir()) == []


def test_file_changed_after_preview_is_refused(tmp_path):
    root, conn, fid = build(tmp_path)
    trash, _ = fake_trash(tmp_path)
    plan = preview_delete(conn, fid)
    (root / "inbox" / "a.txt").write_text("hello world, now much longer", encoding="utf-8")
    assert not execute_delete(conn, plan.token, trash=trash).ok
    assert (root / "inbox" / "a.txt").exists()


def test_disabled_root_blocks_delete(tmp_path):
    _, conn, fid = build(tmp_path)
    conn.execute("UPDATE index_roots SET enabled = 0")
    conn.commit()
    assert not preview_delete(conn, fid).ok


def test_oversized_file_is_rejected(tmp_path, monkeypatch):
    root, conn, fid = build(tmp_path)
    monkeypatch.setattr(delete_mod, "MAX_DELETE_BYTES", 1)
    assert not preview_delete(conn, fid).ok
    assert (root / "inbox" / "a.txt").exists()


def test_trash_error_leaves_the_file(tmp_path):
    root, conn, fid = build(tmp_path)

    def broken(path):
        raise OSError("no recycle bin on this drive")

    res = execute_delete(conn, preview_delete(conn, fid).token, trash=broken)
    assert not res.ok
    assert (root / "inbox" / "a.txt").exists()
    assert last_status(conn) == "failed"


def test_trash_that_does_nothing_is_reported_as_failure(tmp_path):
    _, conn, fid = build(tmp_path)
    res = execute_delete(conn, preview_delete(conn, fid).token, trash=lambda p: None)
    assert not res.ok
    status = conn.execute("SELECT status FROM files WHERE file_id = ?", (fid,)).fetchone()[0]
    assert status == "active"


def test_undo_of_delete_is_refused(tmp_path):
    _, conn, fid = build(tmp_path)
    trash, _ = fake_trash(tmp_path)
    res = execute_delete(conn, preview_delete(conn, fid).token, trash=trash)
    out = undo(conn, res.operation_id)
    assert not out.ok
    assert "Recycle Bin" in out.message


def test_unknown_file_id_is_rejected(tmp_path):
    _, conn, _ = build(tmp_path)
    assert not preview_delete(conn, 9999).ok
