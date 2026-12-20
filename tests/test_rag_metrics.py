"""Retrieval metrics on hand-computed cases, and the paired comparison."""

import math

import pytest

from tradeassist.rag.metrics import evaluate, hit_at_k, mrr, ndcg_at_k, paired, recall_at_k


def test_ndcg_by_hand() -> None:
    # ranked a, b, c with b and c relevant: DCG = 1/log2(3) + 1/log2(4); ideal = 1 + 1/log2(3)
    expected = (1 / math.log2(3) + 1 / math.log2(4)) / (1 + 1 / math.log2(3))
    assert ndcg_at_k(["a", "b", "c"], {"b": 1, "c": 1}, 3) == pytest.approx(expected)
    assert ndcg_at_k(["b", "c", "a"], {"b": 1, "c": 1}, 3) == pytest.approx(1.0)
    assert ndcg_at_k(["a"], {"b": 1}, 10) == 0.0


def test_recall_hit_mrr_and_duplicates() -> None:
    ranked = ["x", "a", "a", "b", "y"]  # overlapping chunks can repeat an id; it counts once
    assert recall_at_k(ranked, {"a", "b", "z"}, 3) == pytest.approx(2 / 3)
    assert hit_at_k(ranked, {"b"}, 2) == 0.0 and hit_at_k(ranked, {"b"}, 3) == 1.0
    assert mrr(ranked, {"b"}) == pytest.approx(1 / 3)
    assert mrr(ranked, {"q"}) == 0.0


def test_evaluate_skips_queries_without_relevant_documents() -> None:
    scores, skipped = evaluate({"q1": ["a", "b"], "q2": ["c"]}, {"q1": {"b": 1}, "q2": {}}, ks=(1, 2))
    assert skipped == ["q2"]
    assert set(scores) == {"q1"}
    assert scores["q1"]["recall@1"] == 0.0 and scores["q1"]["recall@2"] == 1.0 and scores["q1"]["mrr"] == 0.5


def test_paired_comparison() -> None:
    a = {f"q{i}": 1.0 for i in range(20)}
    b = {f"q{i}": 0.0 if i < 15 else 1.0 for i in range(20)}
    result = paired(a, b, seed=0)
    assert result["n"] == 20 and result["wins"] == 15 and result["losses"] == 0 and result["ties"] == 5
    assert result["mean_diff"] == pytest.approx(0.75)
    assert 0.5 < result["ci_low"] < result["ci_high"] <= 1.0
    assert result["sign_p"] < 0.001
    same = paired(a, a)
    assert (same["ci_low"], same["ci_high"], same["sign_p"]) == (0.0, 0.0, 1.0)
