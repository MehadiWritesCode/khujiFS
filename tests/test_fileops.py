import os

import pytest

from khujifs.indexing.scanner import scan_root
from khujifs.memory.db import connect
from khujifs.ops.fileops import TOKEN_TTL_SECONDS, execute, preview_copy, preview_move, undo
from khujifs.policy.paths import check_source, enabled_roots


def build(tmp_path):
    root = tmp_path / "root"
    (root / "inbox").mkdir(parents=True)
    (root / "inbox" / "a.txt").write_text("hello", encoding="utf-8")
    outside = tmp_path / "outside"
    outside.mkdir()
    conn = connect(tmp_path / "test.db")
    scan_root(conn, str(root))
    fid = conn.execute("SELECT file_id FROM files WHERE name = 'a.txt'").fetchone()["file_id"]
    return root, outside, conn, fid


def same(a, b):
    return os.path.normcase(os.path.realpath(str(a))) == os.path.normcase(os.path.realpath(str(b)))


def indexed_path(conn, fid):
    return conn.execute("SELECT current_path FROM files WHERE file_id = ?", (fid,)).fetchone()[0]


def last_status(conn):
    return conn.execute(
        "SELECT status FROM operation_log ORDER BY operation_id DESC"
    ).fetchone()["status"]


def symlink_or_skip(link, target, is_dir):
    try:
        os.symlink(str(target), str(link), target_is_directory=is_dir)
    except (OSError, NotImplementedError):
        pytest.skip("symbolic links are not available here")


def test_preview_changes_nothing(tmp_path):
    root, _, conn, fid = build(tmp_path)
    plan = preview_move(conn, fid, "archive")
    assert plan.ok and plan.token
    assert (root / "inbox" / "a.txt").exists()
    assert not (root / "archive").exists()


def test_move_updates_disk_and_index(tmp_path):
    root, _, conn, fid = build(tmp_path)
    res = execute(conn, preview_move(conn, fid, "archive").token)
    assert res.ok
    assert not (root / "inbox" / "a.txt").exists()
    assert (root / "archive" / "a.txt").read_text(encoding="utf-8") == "hello"
    assert same(indexed_path(conn, fid), root / "archive" / "a.txt")
    assert last_status(conn) == "done"


def test_copy_keeps_original_and_index(tmp_path):
    root, _, conn, fid = build(tmp_path)
    before = indexed_path(conn, fid)
    assert execute(conn, preview_copy(conn, fid, "backup").token).ok
    assert (root / "inbox" / "a.txt").exists()
    assert (root / "backup" / "a.txt").exists()
    assert indexed_path(conn, fid) == before


def test_existing_file_at_destination_is_never_overwritten(tmp_path):
    root, _, conn, fid = build(tmp_path)
    (root / "archive").mkdir()
    (root / "archive" / "a.txt").write_text("other", encoding="utf-8")
    plan = preview_move(conn, fid, "archive")
    assert not plan.ok and plan.token is None
    assert (root / "archive" / "a.txt").read_text(encoding="utf-8") == "other"
    assert last_status(conn) == "rejected"


def test_destination_with_dotdot_is_rejected(tmp_path):
    root, outside, conn, fid = build(tmp_path)
    plan = preview_move(conn, fid, "../outside")
    assert not plan.ok
    assert list(outside.iterdir()) == []


def test_absolute_destination_outside_root_is_rejected(tmp_path):
    _, outside, conn, fid = build(tmp_path)
    assert not preview_copy(conn, fid, str(outside)).ok


def test_same_folder_is_rejected(tmp_path):
    _, _, conn, fid = build(tmp_path)
    assert not preview_move(conn, fid, "inbox").ok


def test_symlinked_folder_cannot_be_used_to_escape(tmp_path):
    root, outside, conn, fid = build(tmp_path)
    symlink_or_skip(root / "link", outside, True)
    plan = preview_move(conn, fid, "link")
    assert not plan.ok
    assert list(outside.iterdir()) == []


def test_symlink_source_is_refused(tmp_path):
    root, _, conn, _ = build(tmp_path)
    symlink_or_skip(root / "ln.txt", root / "inbox" / "a.txt", False)
    assert check_source(root / "ln.txt", enabled_roots(conn)) != []


def test_disabled_root_blocks_operations(tmp_path):
    _, _, conn, fid = build(tmp_path)
    conn.execute("UPDATE index_roots SET enabled = 0")
    conn.commit()
    assert not preview_move(conn, fid, "archive").ok


def test_unknown_file_id_is_rejected(tmp_path):
    _, _, conn, _ = build(tmp_path)
    assert not preview_move(conn, 9999, "archive").ok


def test_token_is_single_use(tmp_path):
    _, _, conn, fid = build(tmp_path)
    token = preview_copy(conn, fid, "backup").token
    assert execute(conn, token).ok
    assert not execute(conn, token).ok


def test_unknown_token_is_rejected(tmp_path):
    _, _, conn, _ = build(tmp_path)
    assert not execute(conn, "not-a-real-token").ok


def test_expired_token_does_nothing(tmp_path):
    root, _, conn, fid = build(tmp_path)
    plan = preview_move(conn, fid, "archive", now=1000.0)
    res = execute(conn, plan.token, now=1000.0 + TOKEN_TTL_SECONDS + 1)
    assert not res.ok
    assert (root / "inbox" / "a.txt").exists()
    assert last_status(conn) == "expired"


def test_file_changed_after_preview_is_refused(tmp_path):
    root, _, conn, fid = build(tmp_path)
    plan = preview_move(conn, fid, "archive")
    (root / "inbox" / "a.txt").write_text("hello world, now longer", encoding="utf-8")
    assert not execute(conn, plan.token).ok
    assert (root / "inbox" / "a.txt").exists()


def test_undo_move_restores_file_and_index(tmp_path):
    root, _, conn, fid = build(tmp_path)
    original = indexed_path(conn, fid)
    res = execute(conn, preview_move(conn, fid, "archive").token)
    assert undo(conn, res.operation_id).ok
    assert (root / "inbox" / "a.txt").exists()
    assert not (root / "archive" / "a.txt").exists()
    assert same(indexed_path(conn, fid), original)
    assert last_status(conn) == "undone"


def test_undo_refuses_when_original_spot_is_taken(tmp_path):
    root, _, conn, fid = build(tmp_path)
    res = execute(conn, preview_move(conn, fid, "archive").token)
    (root / "inbox" / "a.txt").write_text("new file", encoding="utf-8")
    assert not undo(conn, res.operation_id).ok
    assert (root / "archive" / "a.txt").exists()


def test_undo_of_copy_never_deletes_the_copy(tmp_path):
    root, _, conn, fid = build(tmp_path)
    res = execute(conn, preview_copy(conn, fid, "backup").token)
    out = undo(conn, res.operation_id)
    assert not out.ok
    assert (root / "backup" / "a.txt").exists()


def test_search_still_finds_a_moved_file(tmp_path):
    from khujifs.indexing.indexer import index_content
    from khujifs.retrieval.keyword import search_keyword

    root, _, conn, fid = build(tmp_path)
    index_content(conn)
    execute(conn, preview_move(conn, fid, "archive").token)
    results = search_keyword(conn, "hello")
    assert [r["name"] for r in results] == ["a.txt"]
    assert same(results[0]["path"], root / "archive" / "a.txt")
