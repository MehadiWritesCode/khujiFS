import unicodedata

import pytest

from khujifs.nlp.intent import classify


def nfc(text):
    return unicodedata.normalize("NFC", text)


def test_content_delete_english():
    c = classify("delete the files about education")
    assert (c.intent, c.target, c.by_content) == ("DELETE", "education", True)


def test_content_delete_banglish():
    c = classify("porashona niye file ta delete koro")
    assert (c.intent, c.target, c.by_content) == ("DELETE", "porashona", True)


def test_content_delete_bangla():
    c = classify("পড়ালেখা নিয়ে যে ফাইল আছে সেটা delete করো")
    assert c.intent == "DELETE" and c.by_content
    assert c.target == nfc("পড়ালেখা")


def test_content_move_keeps_destination():
    c = classify("move files about education to archive")
    assert (c.intent, c.target, c.destination, c.by_content) == ("MOVE", "education", "archive", True)


@pytest.mark.parametrize("text", [
    "find files about copy protection",
    "find and delete doc34",
    "notes about delete policy",
    "how to delete files about cricket",
    "do not delete files about cricket",
    "can you delete files about cricket",
])
def test_content_rule_does_not_catch_searches_or_negations(text):
    c = classify(text)
    assert c.intent not in ("DELETE", "MOVE", "COPY") and not c.by_content


def test_file_name_delete_is_not_by_content():
    c = classify("delete doc34.txt")
    assert (c.intent, c.target, c.by_content) == ("DELETE", "doc34.txt", False)


def test_create_folder_and_files():
    c = classify("create folder mylab and create subfolders abc.txt 1.txt 3.txt")
    assert c.intent == "CREATE" and c.destination == ""
    assert c.items == [("folder", "mylab"), ("file", "mylab/abc.txt"),
                       ("file", "mylab/1.txt"), ("file", "mylab/3.txt")]


def test_create_single_bare_name_becomes_a_txt_file():
    c = classify("just abc create koro")
    assert c.intent == "CREATE" and c.items == [("file", "abc.txt")]


def test_create_with_the_name_before_the_noun():
    c = classify("mylab folder toiri koro")
    assert c.items == [("folder", "mylab")]


def test_create_in_a_named_folder():
    c = classify("create abc.txt in archive")
    assert c.destination == "archive" and c.items == [("file", "abc.txt")]


def test_create_inside_the_folder_made_in_the_same_command():
    c = classify("create folder mylab and file abc.txt inside mylab")
    assert c.destination == ""
    assert c.items == [("folder", "mylab"), ("file", "mylab/abc.txt")]


def test_create_keeps_dangerous_names_for_the_real_checks():
    assert classify("create ../evil.txt").items == [("file", "../evil.txt")]
    assert classify("create evil.exe").items == [("file", "evil.exe")]


def test_weak_create_verbs():
    assert classify("make folder reports").intent == "CREATE"
    assert classify("make notes").intent == "SEARCH"
    assert classify("make a copy of doc12.md").intent == "COPY"
    assert classify("doc12.md er copy banao").intent == "COPY"


@pytest.mark.parametrize("text", ["do not create folder x", "how to create a folder", "create"])
def test_create_needs_a_clear_command(text):
    assert classify(text).intent in ("UNKNOWN", "SEARCH")


def test_create_plus_delete_is_ambiguous():
    assert classify("create folder x and delete doc34").intent == "UNKNOWN"
