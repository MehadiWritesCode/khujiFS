from khujifs.eval.labels import language_family, split_relevant

FILES = {
    "a.txt": "english",
    "b.txt": "bangla",
    "c.txt": "banglish",
    "d.txt": "banglish-mixed",
}


def test_language_family():
    assert language_family("banglish_variant") == "banglish"
    assert language_family("banglish-mixed") == "banglish"
    assert language_family("english") == "english"


def test_split_for_bangla_query():
    same, cross = split_relevant("bangla", {"a.txt", "b.txt", "c.txt"}, FILES)
    assert same == {"b.txt"}
    assert cross == {"a.txt", "c.txt"}


def test_split_for_banglish_variant_query():
    same, cross = split_relevant("banglish_variant", {"b.txt", "c.txt", "d.txt"}, FILES)
    assert same == {"c.txt", "d.txt"}
    assert cross == {"b.txt"}


def test_unknown_file_counts_as_cross():
    same, cross = split_relevant("english", {"zzz.txt"}, FILES)
    assert same == set()
    assert cross == {"zzz.txt"}
