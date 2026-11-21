from khujifs.nlp.translit import expand_query, to_bangla


def test_known_words():
    assert to_bangla("shikkha") == "শিক্ষা"
    assert to_bangla("amar") == "আমার"
    assert to_bangla("ebong") == "এবং"
    assert to_bangla("bangla") == "বাংলা"


def test_vowel_after_vowel_is_independent():
    assert to_bangla("dao") == "দাও"
    assert to_bangla("boi") == "বই"


def test_bangla_text_is_unchanged():
    assert to_bangla("শিক্ষার গুরুত্ব") == "শিক্ষার গুরুত্ব"
    assert expand_query("শিক্ষা") == "শিক্ষা"


def test_mixed_text_keeps_bangla_words():
    assert to_bangla("malware বিশ্লেষণ").endswith("বিশ্লেষণ")


def test_expand_keeps_original_and_adds_bangla():
    result = expand_query("shikkha")
    assert result.startswith("shikkha ")
    assert result.endswith("শিক্ষা")
