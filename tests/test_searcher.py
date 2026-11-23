from khujifs.chat.commands import handle_command
from khujifs.chat.searcher import build_search
from khujifs.indexing.indexer import index_content
from khujifs.indexing.scanner import scan_root
from khujifs.memory.db import connect


def build(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    (root / "a.txt").write_text("hello world", encoding="utf-8")
    conn = connect(tmp_path / "test.db")
    scan_root(conn, str(root))
    index_content(conn)
    return conn


def test_default_is_keyword(tmp_path):
    conn = build(tmp_path)
    search, note = build_search(conn, "keyword")
    assert "keyword" in note
    assert search("hello")[0]["name"] == "a.txt"


def test_hybrid_without_an_index_falls_back_to_keyword(tmp_path):
    conn = build(tmp_path)
    search, note = build_search(conn, "hybrid", index_dir=str(tmp_path / "no_indexes"))
    assert "using keyword search" in note
    assert search("hello")[0]["name"] == "a.txt"


def test_custom_search_is_used_for_search_commands(tmp_path):
    conn = build(tmp_path)
    fake = lambda q: [{"file_id": 1, "name": "x.txt", "path": "x", "snippet": ""}]
    resp = handle_command(conn, "find hello", search=fake)
    assert resp.results[0]["name"] == "x.txt"


def test_action_targets_ignore_the_custom_search(tmp_path):
    conn = build(tmp_path)
    fake = lambda q: [{"file_id": 999, "name": "zzz.txt", "path": "zzz", "snippet": ""}]
    resp = handle_command(conn, "delete a.txt", search=fake)
    assert resp.kind == "preview"
    assert resp.plan.source.endswith("a.txt")
