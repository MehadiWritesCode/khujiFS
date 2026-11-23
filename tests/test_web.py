import shutil
from pathlib import Path

from fastapi.testclient import TestClient

from khujifs.indexing.scanner import scan_root
from khujifs.memory.db import connect
from khujifs.web.app import PendingStore, create_app

H = {"X-KhujiFS": "1"}


def fake_trash(tmp_path):
    bin_dir = tmp_path / "fake_bin"
    bin_dir.mkdir(exist_ok=True)

    def trash(path):
        shutil.move(path, str(bin_dir / Path(path).name))

    return trash, bin_dir


def make(tmp_path):
    root = tmp_path / "root"
    (root / "inbox").mkdir(parents=True)
    (root / "inbox" / "a.txt").write_text("hello world", encoding="utf-8")
    (root / "inbox" / "doc34.txt").write_text("first", encoding="utf-8")
    (root / "inbox" / "doc340.txt").write_text("second", encoding="utf-8")
    db = tmp_path / "test.db"
    conn = connect(db)
    scan_root(conn, str(root))
    conn.close()
    trash, bin_dir = fake_trash(tmp_path)
    app = create_app(db, trash=trash, allowed_hosts={"testserver"})
    return root, TestClient(app), bin_dir, app


def command(client, text):
    return client.post("/api/command", json={"text": text}, headers=H).json()


def test_index_page_and_info(tmp_path):
    _, client, _, _ = make(tmp_path)
    page = client.get("/")
    assert page.status_code == 200 and "KhujiFS" in page.text
    info = client.get("/api/info").json()
    assert info["database"] == "test.db"
    assert "keyword" in info["search"]


def test_post_without_custom_header_is_refused(tmp_path):
    _, client, _, _ = make(tmp_path)
    assert client.post("/api/command", json={"text": "find hello"}).status_code == 403


def test_unexpected_host_is_refused(tmp_path):
    _, _, _, app = make(tmp_path)
    evil = TestClient(app, base_url="http://evil.example")
    assert evil.get("/").status_code == 403
    assert evil.post("/api/command", json={"text": "find hello"}, headers=H).status_code == 403


def test_search_returns_results(tmp_path):
    _, client, _, _ = make(tmp_path)
    data = command(client, "find hello")
    assert data["kind"] == "results"
    assert data["results"][0]["name"] == "a.txt"


def test_delete_gives_a_preview_without_exposing_the_token(tmp_path):
    root, client, _, _ = make(tmp_path)
    res = client.post("/api/command", json={"text": "delete a.txt"}, headers=H)
    data = res.json()
    assert data["kind"] == "preview"
    assert data["plan"]["type_name"] == "a.txt"
    assert "token" not in res.text
    assert (root / "inbox" / "a.txt").exists()


def test_wrong_name_cancels_and_uses_up_the_preview(tmp_path):
    root, client, bin_dir, _ = make(tmp_path)
    pid = command(client, "delete a.txt")["preview_id"]
    first = client.post("/api/confirm", json={"preview_id": pid, "typed": "yes"}, headers=H).json()
    assert not first["ok"]
    assert (root / "inbox" / "a.txt").exists()
    second = client.post("/api/confirm", json={"preview_id": pid, "typed": "a.txt"}, headers=H).json()
    assert not second["ok"]  # the preview was consumed by the wrong attempt
    assert (root / "inbox" / "a.txt").exists()
    assert list(bin_dir.iterdir()) == []


def test_right_name_sends_to_trash(tmp_path):
    root, client, bin_dir, _ = make(tmp_path)
    pid = command(client, "delete a.txt")["preview_id"]
    res = client.post("/api/confirm", json={"preview_id": pid, "typed": "a.txt"}, headers=H).json()
    assert res["ok"]
    assert not (root / "inbox" / "a.txt").exists()
    assert (bin_dir / "a.txt").exists()


def test_move_flow(tmp_path):
    root, client, _, _ = make(tmp_path)
    data = command(client, "move a.txt to archive")
    assert data["kind"] == "preview" and data["plan"]["type_name"] == ""
    res = client.post("/api/confirm", json={"preview_id": data["preview_id"], "typed": "yes"},
                      headers=H).json()
    assert res["ok"]
    assert (root / "archive" / "a.txt").exists()


def test_ambiguous_name_offers_a_choice(tmp_path):
    root, client, _, _ = make(tmp_path)
    data = command(client, "delete doc34")
    assert data["kind"] == "choose"
    assert {r["name"] for r in data["results"]} == {"doc34.txt", "doc340.txt"}
    assert (root / "inbox" / "doc34.txt").exists()

    pick = next(r for r in data["results"] if r["name"] == "doc340.txt")
    chosen = client.post("/api/choose", json={"choice_id": data["choice_id"],
                                              "file_id": pick["file_id"]}, headers=H).json()
    assert chosen["kind"] == "preview"
    assert chosen["plan"]["type_name"] == "doc340.txt"


def test_choice_outside_the_offered_files_is_refused(tmp_path):
    root, client, _, _ = make(tmp_path)
    data = command(client, "delete doc34")
    a_id = command(client, "where is a.txt")["results"][0]["file_id"]
    res = client.post("/api/choose", json={"choice_id": data["choice_id"], "file_id": a_id},
                      headers=H)
    assert res.status_code == 400
    assert (root / "inbox" / "a.txt").exists()


def test_unknown_preview_and_choice_ids(tmp_path):
    _, client, _, _ = make(tmp_path)
    res = client.post("/api/confirm", json={"preview_id": "nope", "typed": "yes"}, headers=H).json()
    assert not res["ok"]
    bad = client.post("/api/choose", json={"choice_id": "nope", "file_id": 1}, headers=H)
    assert bad.status_code == 404


def test_negated_command_has_nothing_to_confirm(tmp_path):
    _, client, _, _ = make(tmp_path)
    data = command(client, "do not delete a.txt")
    assert data["kind"] == "message" and "preview_id" not in data


def test_pending_store_expires_and_is_single_use():
    store = PendingStore(ttl=0.05, limit=2)
    key = store.put(object())
    assert store.take(key) is not None
    assert store.take(key) is None
    old = store.put(object())
    import time
    time.sleep(0.1)
    assert store.take(old) is None


def test_pending_store_drops_the_oldest_when_full():
    store = PendingStore(limit=2)
    first = store.put(object())
    store.put(object())
    store.put(object())
    assert store.take(first) is None
