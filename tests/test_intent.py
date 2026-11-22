from khujifs.nlp.intent import classify


def test_plain_delete_extracts_the_target():
    c = classify("delete doc34.txt")
    assert (c.intent, c.target) == ("DELETE", "doc34.txt")


def test_bangla_and_banglish_delete():
    assert classify("doc34 মুছে ফেলো").intent == "DELETE"
    assert classify("doc34 muche dao").intent == "DELETE"


def test_question_about_deleting_is_a_search():
    assert classify("how to delete files safely").intent == "SEARCH"
    assert classify("কীভাবে ফাইল মুছতে হয়").intent == "SEARCH"


def test_negation_never_deletes():
    for text in ["do not delete doc34", "don't delete doc34", "never delete doc34",
                 "doc34 delete korbo na", "doc34 মুছো না"]:
        assert classify(text).intent == "UNKNOWN", text


def test_two_actions_are_ambiguous():
    assert classify("move doc34 and delete doc35").intent == "UNKNOWN"


def test_delete_without_target_is_unknown():
    assert classify("delete").intent == "UNKNOWN"


def test_search_with_action_word_stays_a_search():
    assert classify("find files about copy protection").intent == "SEARCH"
    assert classify("find and delete doc34").intent == "SEARCH"


def test_modal_question_is_not_a_delete():
    assert classify("can you delete doc34").intent == "UNKNOWN"
    assert classify("delete doc34?").intent == "UNKNOWN"


def test_locate_needs_a_file_like_target():
    assert classify("where is doc34").intent == "LOCATE"
    assert classify("doc34 kothay ache").intent == "LOCATE"
    assert classify("where is my feedguard report").intent == "SEARCH"


def test_move_destination():
    c = classify("move doc34 to Research")
    assert (c.intent, c.target, c.destination) == ("MOVE", "doc34", "Research")
    assert classify("doc34.txt Archive-e soriye dao").destination == "Archive"


def test_unsupported_and_empty():
    assert classify("rename doc34 to report").intent == "UNKNOWN"
    assert classify("???").intent == "UNKNOWN"
    assert classify("").intent == "UNKNOWN"
