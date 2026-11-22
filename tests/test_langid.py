from khujifs.nlp.langid import LatinLangDetector, detect_language, make_auto_transform

TRAIN = {
    "english": ["the quick brown fox jumps over the lazy dog", "meeting notes about the project plan"],
    "banglish": ["ami bhalo achi tumi kemon acho", "porashona korle bishoy bhalo vabe mone thake"],
}


def detector():
    return LatinLangDetector().fit(TRAIN)


def test_bangla_script_is_detected_without_the_model():
    assert detect_language("শিক্ষার গুরুত্ব", detector()) == "bangla"


def test_digits_only_is_other():
    assert detect_language("12345", detector()) == "other"


def test_english_and_banglish_are_separated():
    d = detector()
    assert detect_language("the project meeting", d) == "english"
    assert detect_language("tumi bhalo acho", d) == "banglish"


def test_auto_transform_leaves_non_banglish_alone():
    t = make_auto_transform(detector(), "replace")
    assert t("the project meeting") == "the project meeting"
    assert t("শিক্ষা") == "শিক্ষা"


def test_auto_transform_converts_banglish():
    t = make_auto_transform(detector(), "replace")
    assert t("tumi bhalo acho") != "tumi bhalo acho"
