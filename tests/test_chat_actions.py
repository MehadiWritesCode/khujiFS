import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from khujifs.chat.commands import confirm, handle_command, preview_for
from khujifs.indexing.indexer import index_content
from khujifs.indexing.scanner import scan_root
from khujifs.memory.db import connect
from khujifs.web.app import create_app

H = {"X-KhujiFS": "1"}


def build(tmp_path):
    root = tmp_path / "root"
    (root / "inbox").mkdir(parents=True)
    (root / "inbox" / "a.txt").write_text("education notes for school", encoding="utf-8")
    (root / "inbox" / "b.txt").write_text("cricket match report", encoding="utf-8")
    conn = connect(tmp_path / "t.db")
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


def test_content_delete_offers_a_list_and_changes_nothing(tmp_path):
    root, conn = build(tmp_path)
    before = snapshot(root)
    resp = handle_command(conn, "delete the files about education")
    assert resp.kind == "choose" and resp.plan is None
    assert [r["name"] for r in resp.results] == ["a.txt"]
    assert "guesses" in resp.message
    assert snapshot(root) == before
    assert {r[0] for r in conn.execute("SELECT status FROM files")} == {"active"}


def test_content_delete_full_flow_needs_the_typed_name(tmp_path):
    root, conn = build(tmp_path)
    trash, bin_dir = fake_trash(tmp_path)
    resp = handle_command(conn, "delete the files about education")
    preview = preview_for(conn, resp.command, resp.results[0]["file_id"])
    assert preview.kind == "preview"
    assert not confirm(conn, preview, "yes", trash=trash).ok
    assert (root / "inbox" / "a.txt").exists()
    assert confirm(conn, preview, "a.txt", trash=trash).ok
    assert (bin_dir / "a.txt").exists()


def test_content_move_without_a_destination_gives_no_list(tmp_path):
    _, conn = build(tmp_path)
    resp = handle_command(conn, "move files about education")
    assert resp.kind == "message" and resp.plan is None


def test_content_topic_without_a_match(tmp_path):
    _, conn = build(tmp_path)
    resp = handle_command(conn, "delete files about astronomy")
    assert resp.kind == "message" and resp.plan is None


def test_create_preview_then_confirm(tmp_path):
    root, conn = build(tmp_path)
    before = snapshot(root)
    resp = handle_command(conn, "create folder mylab and create subfolders abc.txt 1.txt 3.txt")
    assert resp.kind == "preview" and len(resp.plan.items) == 4
    assert snapshot(root) == before
    assert not confirm(conn, resp, "no").ok
    assert snapshot(root) == before
    assert confirm(conn, resp, "YES").ok
    assert (root / "mylab" / "abc.txt").exists() and (root / "mylab" / "3.txt").exists()


def test_create_single_name(tmp_path):
    root, conn = build(tmp_path)
    resp = handle_command(conn, "just abc create koro")
    assert resp.kind == "preview"
    assert confirm(conn, resp, "yes").ok
    assert (root / "abc.txt").exists()


@pytest.mark.parametrize("text", [
    "create ../evil.txt", "create evil.exe", "create a.txt in nowhere",
    "create folder con",
])
def test_bad_create_commands_change_nothing(tmp_path, text):
    root, conn = build(tmp_path)
    before = snapshot(root)
    resp = handle_command(conn, text)
    assert resp.kind == "message" and resp.plan is None
    assert snapshot(root) == before


def test_web_create_flow(tmp_path):
    root, conn = build(tmp_path)
    db = tmp_path / "t.db"
    conn.close()
    client = TestClient(create_app(db, allowed_hosts={"testserver"}))
    data = client.post("/api/command", json={"text": "create folder mylab and file abc.txt"},
                       headers=H).json()
    assert data["kind"] == "preview" and len(data["plan"]["items"]) == 2
    assert not (root / "mylab").exists()
    res = client.post("/api/confirm", json={"preview_id": data["preview_id"], "typed": "yes"},
                      headers=H).json()
    assert res["ok"] and (root / "mylab" / "abc.txt").exists()


def test_bare_name_matching_a_folder_becomes_a_txt_file(tmp_path):
    root, conn = build(tmp_path)
    resp = handle_command(conn, "create inbox")
    assert resp.kind == "preview"
    assert any(item.endswith("inbox.txt") for item in resp.plan.items)
    assert (root / "inbox").is_dir() and not (root / "inbox.txt").exists()
