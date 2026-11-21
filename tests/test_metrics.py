from khujifs.eval.metrics import hit_at_k, mean, recall_at_k, reciprocal_rank


def test_recall_at_k_partial():
    ranked = ["a", "b", "c", "d"]
    assert recall_at_k(ranked, {"a", "d"}, 2) == 0.5
    assert recall_at_k(ranked, {"a", "d"}, 4) == 1.0


def test_recall_with_no_relevant_is_zero():
    assert recall_at_k(["a"], set(), 5) == 0.0


def test_hit_at_k():
    assert hit_at_k(["a", "b"], {"b"}, 1) == 0.0
    assert hit_at_k(["a", "b"], {"b"}, 2) == 1.0


def test_reciprocal_rank():
    assert reciprocal_rank(["x", "y", "a"], {"a"}) == 1 / 3
    assert reciprocal_rank(["x", "y"], {"a"}) == 0.0
    assert reciprocal_rank(["a"], {"a"}) == 1.0


def test_mean_handles_empty():
    assert mean([]) == 0.0
    assert mean([1.0, 0.0]) == 0.5
