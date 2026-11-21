import pytest

from khujifs.retrieval.hybrid import rrf_fuse


def item(fid, name, snippet=""):
    return {"file_id": fid, "name": name, "snippet": snippet, "score": 0.0}


def test_file_in_both_lists_beats_file_in_one():
    keyword = [item(1, "a"), item(2, "b")]
    dense = [item(3, "c"), item(1, "a")]
    fused = rrf_fuse([keyword, dense])
    assert fused[0]["name"] == "a"


def test_rank_one_in_one_list_beats_rank_two():
    fused = rrf_fuse([[item(1, "a"), item(2, "b")]])
    assert [r["name"] for r in fused] == ["a", "b"]


def test_keyword_snippet_is_kept():
    keyword = [item(1, "a", "kw snippet")]
    dense = [item(1, "a", "dense snippet")]
    assert rrf_fuse([keyword, dense])[0]["snippet"] == "kw snippet"


def test_limit_and_empty_input():
    many = [item(i, str(i)) for i in range(20)]
    assert len(rrf_fuse([many], limit=5)) == 5
    assert rrf_fuse([[], []]) == []


def test_heavier_weight_wins_a_disagreement():
    keyword = [item(1, "kw_top")]
    dense = [item(2, "dense_top")]
    assert rrf_fuse([keyword, dense], weights=[1.0, 3.0])[0]["name"] == "dense_top"
    assert rrf_fuse([keyword, dense], weights=[3.0, 1.0])[0]["name"] == "kw_top"


def test_zero_weight_ignores_a_list():
    keyword = [item(1, "kw")]
    dense = [item(2, "dense")]
    fused = rrf_fuse([keyword, dense], weights=[0.0, 1.0])
    assert [r["name"] for r in fused] == ["dense"]


def test_weights_length_must_match():
    with pytest.raises(ValueError):
        rrf_fuse([[item(1, "a")]], weights=[1.0, 2.0])
