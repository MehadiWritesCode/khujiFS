import os

from khujifs.policy.paths import containing_root, is_within, resolve_destination


def test_inside_and_outside(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    assert is_within(root / "a" / "b.txt", root)
    assert is_within(root, root)
    assert not is_within(tmp_path / "other" / "b.txt", root)


def test_dotdot_cannot_escape(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    assert not is_within(root / ".." / "x.txt", root)


def test_sibling_with_same_prefix_is_outside(tmp_path):
    root = tmp_path / "root"
    sibling = tmp_path / "root2"
    root.mkdir()
    sibling.mkdir()
    assert not is_within(sibling / "f.txt", root)


def test_resolve_destination_relative_and_absolute(tmp_path):
    root = tmp_path / "root"
    assert resolve_destination(root, "a/b") == root / "a" / "b"
    absolute = tmp_path / "elsewhere"
    assert resolve_destination(root, str(absolute)) == absolute
    assert not is_within(resolve_destination(root, "../x"), root)


def test_containing_root_picks_the_right_one(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir()
    b.mkdir()
    found = containing_root(b / "f.txt", [a, b])
    assert os.path.normcase(str(found)) == os.path.normcase(str(b))
    assert containing_root(tmp_path / "c" / "f.txt", [a, b]) is None
