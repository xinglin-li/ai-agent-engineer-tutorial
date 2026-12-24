"""Hard negatives for retrieval fine-tuning: hard but not secretly relevant, and only for pairs the teacher believes."""

import math
from collections.abc import Callable

from tradeassist.rag.finetune import margin_rows, mine_hard_negatives


def _scorer(scores: dict[str, float]) -> Callable[[str, list[str]], list[float]]:
    def score(query: str, texts: list[str]) -> list[float]:
        return [scores[t] for t in texts]

    return score


def test_negatives_skip_positives_and_near_duplicates_of_them() -> None:
    queries = {"q1": "What drove the margin change?"}
    positives = {"q1": ("d-pos", "pos")}
    ranked = {"q1": [("d-pos", "pos"), ("d-a", "a"), ("d-b", "b"), ("d-c", "c"), ("d-d", "d")]}
    teacher = {
        "pos": 0.90,
        "a": 0.88,
        "b": 0.40,
        "c": 0.20,
        "d": 0.10,
    }  # "a" scores 98% of the positive: likely relevant
    (row,) = mine_hard_negatives(queries, positives, ranked, _scorer(teacher), n_negatives=2, max_ratio=0.95)
    assert row.negatives == ["b", "c"]  # hardest remaining, in first-stage order
    assert row.positive_score == 0.90 and row.negative_scores == [0.40, 0.20]


def test_pairs_the_teacher_does_not_believe_are_dropped() -> None:
    queries = {"q1": "q", "q2": "q"}
    positives = {"q1": ("p1", "pos1"), "q2": ("p2", "pos2")}
    ranked = {"q1": [("x", "x")], "q2": [("x", "x")]}
    teacher = {"pos1": 0.2, "pos2": 0.8, "x": 0.1}
    rows = mine_hard_negatives(queries, positives, ranked, _scorer(teacher), min_positive=0.5)
    assert [r.query_id for r in rows] == ["q2"]


def test_margin_rows_carry_the_teacher_margin() -> None:
    queries = {"q1": "q"}
    positives = {"q1": ("p", "pos")}
    ranked = {"q1": [("a", "a"), ("b", "b")]}
    rows = margin_rows(mine_hard_negatives(queries, positives, ranked, _scorer({"pos": 0.9, "a": 0.3, "b": 0.1})))
    assert [(r["query"], r["positive"], r["negative"]) for r in rows] == [("q", "pos", "a"), ("q", "pos", "b")]
    assert [round(r["label"], 6) for r in rows] == [0.6, 0.8]
    assert all(not math.isnan(r["label"]) for r in rows)
