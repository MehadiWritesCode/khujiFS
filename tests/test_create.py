import os

import pytest

from khujifs.indexing.scanner import scan_root
from khujifs.memory.db import connect
from khujifs.ops.create import execute_create, preview_create, undo_any, undo_create
from khujifs.ops.delete import execute_delete
from khujifs.ops.fileops import TOKEN_TTL_SECONDS, execute, preview_move, undo
from khujifs.policy.names import MAX_ITEMS
from khujifs.retrieval.filename import search_filename

LAB = [("folder", "mylab"), ("file", "mylab/a.txt"), ("file", "mylab/1.txt")]


def build(tmp_path):
    root = tmp_path / "root"
    (root / "inbox").mkdir(parents=True)
    (root / "inbox" / "keep.txt").write_text("keep", encoding="utf-8")
    conn = connect(tmp_path / "t.db")
    scan_root(conn, str(root))
    return root, conn


def snapshot(root):
    return sorted(str(p.relative_to(root)) for p in root.rglob("*"))


def last_status(conn):
    return conn.execute("SELECT status FROM operation_log ORDER BY operation_id DESC").fetchone()[0]


def test_preview_changes_nothing(tmp_path):
    root, conn = build(tmp_path)
    before = snapshot(root)
    plan = preview_create(conn, LAB)
    assert plan.ok and plan.token and len(plan.items) == 3
    assert snapshot(root) == before


def test_execute_creates_empty_items_and_indexes_them(tmp_path):
    root, conn = build(tmp_path)
    res = execute_create(conn, preview_create(conn, LAB).token)
    assert res.ok
    assert (root / "mylab").is_dir()
    assert (root / "mylab" / "a.txt").read_text(encoding="utf-8") == ""
    assert (root / "mylab" / "1.txt").exists()
    assert "a.txt" in [r["name"] for r in search_filename(conn, "a.txt")]
    assert last_status(conn) == "done"


def test_create_in_an_existing_folder(tmp_path):
    root, conn = build(tmp_path)
    assert execute_create(conn, preview_create(conn, [("file", "new.txt")], "inbox").token).ok
    assert (root / "inbox" / "new.txt").exists()


def test_existing_target_is_never_overwritten(tmp_path):
    root, conn = build(tmp_path)
    before = snapshot(root)
    plan = preview_create(conn, [("file", "keep.txt")], "inbox")
    assert not plan.ok and plan.token is None
    assert (root / "inbox" / "keep.txt").read_text(encoding="utf-8") == "keep"
    assert snapshot(root) == before
    assert last_status(conn) == "rejected"


@pytest.mark.parametrize("items,parent", [
    ([("file", "../x.txt")], ""),
    ([("file", "a.txt")], "../outside"),
    ([("file", "evil.exe")], ""),
    ([("file", "con.txt")], ""),
    ([("folder", "bad:name")], ""),
    ([("file", "noext")], ""),
    ([("file", "a\\b.txt")], ""),
    ([("file", "a.txt")], "nope"),
    ([("file", "a.txt"), ("file", "A.TXT")], ""),
    ([("file", "x/y.txt")], ""),
    ([], ""),
])
def test_unsafe_or_wrong_plans_are_rejected(tmp_path, items, parent):
    root, conn = build(tmp_path)
    before = snapshot(root)
    plan = preview_create(conn, items, parent)
    assert not plan.ok and plan.token is None
    assert snapshot(root) == before


def test_too_many_items_are_rejected(tmp_path):
    _, conn = build(tmp_path)
    many = [("file", f"f{i}.txt") for i in range(MAX_ITEMS + 1)]
    assert not preview_create(conn, many).ok


def test_disabled_root_blocks_create(tmp_path):
    _, conn = build(tmp_path)
    conn.execute("UPDATE index_roots SET enabled = 0")
    conn.commit()
    assert not preview_create(conn, LAB).ok


def test_two_roots_need_a_named_root(tmp_path):
    root, conn = build(tmp_path)
    root2 = tmp_path / "root2"
    root2.mkdir()
    scan_root(conn, str(root2))
    assert not preview_create(conn, [("file", "x.txt")]).ok
    assert execute_create(conn, preview_create(conn, [("file", "x.txt")], "root2").token).ok
    assert (root2 / "x.txt").exists()


def test_token_is_single_use_unknown_and_expiring(tmp_path):
    root, conn = build(tmp_path)
    token = preview_create(conn, [("file", "a.txt")]).token
    assert execute_create(conn, token).ok
    assert not execute_create(conn, token).ok
    assert not execute_create(conn, "nope").ok
    plan = preview_create(conn, [("file", "b.txt")], now=1000.0)
    res = execute_create(conn, plan.token, now=1000.0 + TOKEN_TTL_SECONDS + 1)
    assert not res.ok and not (root / "b.txt").exists()
    assert last_status(conn) == "expired"


def test_target_appearing_after_the_preview_stops_everything(tmp_path):
    root, conn = build(tmp_path)
    plan = preview_create(conn, LAB)
    (root / "mylab").mkdir()
    assert not execute_create(conn, plan.token).ok
    assert snapshot(root).count("mylab") == 1 and not (root / "mylab" / "a.txt").exists()


def test_tokens_do_not_work_across_operation_types(tmp_path):
    root, conn = build(tmp_path)
    create_token = preview_create(conn, [("file", "a.txt")]).token
    assert not execute(conn, create_token).ok
    assert not execute_delete(conn, create_token).ok
    fid = conn.execute("SELECT file_id FROM files WHERE name = 'keep.txt'").fetchone()[0]
    move_token = preview_move(conn, fid, "archive").token
    assert not execute_create(conn, move_token).ok
    assert (root / "inbox" / "keep.txt").exists()


def test_undo_removes_what_was_created(tmp_path):
    root, conn = build(tmp_path)
    res = execute_create(conn, preview_create(conn, LAB).token)
    out = undo_create(conn, res.operation_id)
    assert out.ok
    assert not (root / "mylab").exists()
    assert last_status(conn) == "undone"
    status = conn.execute("SELECT status FROM files WHERE name = 'a.txt'").fetchone()[0]
    assert status == "deleted"


def test_undo_refuses_an_edited_file(tmp_path):
    root, conn = build(tmp_path)
    res = execute_create(conn, preview_create(conn, LAB).token)
    (root / "mylab" / "a.txt").write_text("my notes", encoding="utf-8")
    assert not undo_create(conn, res.operation_id).ok
    assert (root / "mylab" / "a.txt").read_text(encoding="utf-8") == "my notes"
    assert (root / "mylab" / "1.txt").exists()


def test_undo_refuses_a_folder_with_foreign_files(tmp_path):
    root, conn = build(tmp_path)
    res = execute_create(conn, preview_create(conn, LAB).token)
    (root / "mylab" / "mine.txt").write_text("x", encoding="utf-8")
    assert not undo_create(conn, res.operation_id).ok
    assert (root / "mylab" / "mine.txt").exists() and (root / "mylab" / "a.txt").exists()


def test_move_undo_refuses_a_create_and_undo_any_dispatches(tmp_path):
    root, conn = build(tmp_path)
    res = execute_create(conn, preview_create(conn, [("file", "a.txt")]).token)
    assert not undo(conn, res.operation_id).ok
    assert (root / "a.txt").exists()
    assert undo_any(conn, res.operation_id).ok
    assert not (root / "a.txt").exists()
