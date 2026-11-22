import shutil
from pathlib import Path

import pytest

from khujifs.chat.commands import confirm, handle_command, preview_for
from khujifs.indexing.indexer import index_content
from khujifs.indexing.scanner import scan_root
from khujifs.memory.db import connect


def build(tmp_path):
    root = tmp_path / "root"
    (root / "inbox").mkdir(parents=True)
    (root / "inbox" / "a.txt").write_text("hello world", encoding="utf-8")
    (root / "inbox" / "doc34.txt").write_text("first", encoding="utf-8")
    (root / "inbox" / "doc340.txt").write_text("second", encoding="utf-8")
    conn = connect(tmp_path / "test.db")
    scan_root(conn, str(root))
    index_content(conn)
    return root, conn


def snapshot(root):
    return sorted(str(p.relative_to(root)) for p in root.rglob("*"))


def fake_trash(tmp_path):
    bin_dir = tmp_path / "fake_bin"
    bin_dir.mkdir(exist_ok=True)

    def trash(path):
        shutil.move(path, str(bin_dir / Path(path).name))

    return trash, bin_dir


def test_search_returns_results(tmp_path):
    _, conn = build(tmp_path)
    resp = handle_command(conn, "find hello")
    assert resp.kind == "results"
    assert resp.results[0]["name"] == "a.txt"


def test_locate_uses_the_file_name(tmp_path):
    _, conn = build(tmp_path)
    resp = handle_command(conn, "where is a.txt")
    assert resp.kind == "results"
    assert resp.results[0]["name"] == "a.txt"


@pytest.mark.parametrize("text", [
    "delete a.txt",
    "move a.txt to archive",
    "copy a.txt to backup",
    "delete doc34",
    "delete zzz1.txt",
    "do not delete a.txt",
    "move a.txt",
])
def test_handle_command_never_changes_files(tmp_path, text):
    root, conn = build(tmp_path)
    before = snapshot(root)
    handle_command(conn, text)
    assert snapshot(root) == before
    statuses = {r[0] for r in conn.execute("SELECT status FROM files")}
    assert statuses == {"active"}


def test_delete_one_match_gives_a_preview(tmp_path):
    _, conn = build(tmp_path)
    resp = handle_command(conn, "delete a.txt")
    assert resp.kind == "preview"
    assert resp.plan.ok and resp.plan.op == "DELETE"


def test_ambiguous_name_asks_which_file(tmp_path):
    root, conn = build(tmp_path)
    resp = handle_command(conn, "delete doc34")
    assert resp.kind == "choose"
    assert {r["name"] for r in resp.results} == {"doc34.txt", "doc340.txt"}
    assert resp.plan is None
    assert (root / "inbox" / "doc34.txt").exists()


def test_full_name_picks_only_the_exact_file(tmp_path):
    _, conn = build(tmp_path)
    resp = handle_command(conn, "delete doc34.txt")
    assert resp.kind == "preview"
    assert resp.plan.source.endswith("doc34.txt")


def test_action_target_is_never_taken_from_content(tmp_path):
    _, conn = build(tmp_path)
    # "hello" appears inside a.txt, but there is no file named like that
    resp = handle_command(conn, "delete hello.txt")
    assert resp.kind == "message"
    assert resp.plan is None


def test_negated_and_unknown_commands_do_nothing(tmp_path):
    _, conn = build(tmp_path)
    resp = handle_command(conn, "do not delete a.txt")
    assert resp.kind == "message" and resp.plan is None


def test_move_without_destination_is_not_previewed(tmp_path):
    _, conn = build(tmp_path)
    resp = handle_command(conn, "move a.txt")
    assert resp.kind == "message" and resp.plan is None


def test_choose_then_preview_for_the_picked_file(tmp_path):
    _, conn = build(tmp_path)
    resp = handle_command(conn, "delete doc34")
    picked = next(r for r in resp.results if r["name"] == "doc340.txt")
    preview = preview_for(conn, resp.command, picked["file_id"])
    assert preview.kind == "preview"
    assert preview.plan.source.endswith("doc340.txt")


def test_delete_with_wrong_confirmation_changes_nothing(tmp_path):
    root, conn = build(tmp_path)
    trash, bin_dir = fake_trash(tmp_path)
    resp = handle_command(conn, "delete a.txt")
    result = confirm(conn, resp, "yes", trash=trash)
    assert not result.ok
    assert (root / "inbox" / "a.txt").exists()
    assert list(bin_dir.iterdir()) == []


def test_delete_with_typed_name_goes_to_trash(tmp_path):
    root, conn = build(tmp_path)
    trash, bin_dir = fake_trash(tmp_path)
    resp = handle_command(conn, "delete a.txt")
    assert confirm(conn, resp, "a.txt", trash=trash).ok
    assert not (root / "inbox" / "a.txt").exists()
    assert (bin_dir / "a.txt").exists()


def test_move_needs_yes(tmp_path):
    root, conn = build(tmp_path)
    resp = handle_command(conn, "move a.txt to archive")
    assert not confirm(conn, resp, "no").ok
    assert (root / "inbox" / "a.txt").exists()
    assert confirm(conn, resp, "YES").ok
    assert (root / "archive" / "a.txt").exists()


def test_copy_keeps_the_original(tmp_path):
    root, conn = build(tmp_path)
    resp = handle_command(conn, "copy a.txt to backup")
    assert confirm(conn, resp, "yes").ok
    assert (root / "inbox" / "a.txt").exists()
    assert (root / "backup" / "a.txt").exists()


def test_confirm_without_a_preview_does_nothing(tmp_path):
    _, conn = build(tmp_path)
    resp = handle_command(conn, "find hello")
    assert not confirm(conn, resp, "yes").ok
