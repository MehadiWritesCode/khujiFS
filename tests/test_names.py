import pytest

from khujifs.policy.names import file_extension, validate_component


def test_good_names():
    assert validate_component("mylab", "folder") == []
    assert validate_component("abc.txt", "file") == []
    assert validate_component("পড়া.md", "file") == []


@pytest.mark.parametrize("name,kind", [
    ("..", "folder"), (".", "folder"), ("a.", "folder"), (" a", "folder"), ("", "file"),
    ("bad:name", "folder"), ("a/b", "folder"), ("a\\b", "folder"), ("a*b.txt", "file"),
    ("con", "folder"), ("NUL.txt", "file"), ("x" * 101, "folder"),
    ("evil.exe", "file"), ("run.bat", "file"), ("noext", "file"), ("note.txt\n", "file"),
])
def test_bad_names_are_rejected(name, kind):
    assert validate_component(name, kind) != []


def test_file_extension():
    assert file_extension("A.TXT") == "txt"
    assert file_extension("abc") == ""
