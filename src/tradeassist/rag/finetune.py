"""Training data for retrieval fine-tuning: hard negatives filtered by a teacher reranker.

For each (query, positive) pair the first-stage retriever ranks candidates; the hardest ones that are not the
positive become negatives. Two filters use a large reranker as the teacher (positive-aware mining, as in
NV-Retriever, arXiv 2407.15831):

- a negative the teacher scores at `max_ratio` of the positive or more is probably relevant too (an unlabeled
  positive), and training to push it away would teach the wrong thing, so it is skipped;
- a pair whose positive the teacher scores below `min_positive` is dropped: for generated questions this catches
  a question the passage does not actually answer.

The teacher's scores are kept, so the same rows train a small reranker by distillation (`margin_rows`, for a
Margin-MSE loss: the student learns the teacher's score gap between the positive and each negative).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

Scorer = Callable[[str, list[str]], list[float]]


@dataclass(frozen=True)
class MinedPair:
    query_id: str
    query: str
    positive: str
    negatives: list[str]
    positive_score: float
    negative_scores: list[float]


def mine_hard_negatives(
    queries: Mapping[str, str],
    positives: Mapping[str, tuple[str, str]],
    ranked: Mapping[str, Sequence[tuple[str, str]]],
    teacher: Scorer,
    n_negatives: int = 7,
    max_ratio: float = 0.95,
    min_positive: float = 0.0,
) -> list[MinedPair]:
    """`positives` maps a query id to (doc id, text); `ranked` to the first stage's (doc id, text) list, best first.
    Teacher scores must be on a 0-1 scale (relevance probabilities) for the ratio to mean anything."""
    out = []
    for qid, query in queries.items():
        pos_id, pos_text = positives[qid]
        candidates = [(d, t) for d, t in ranked.get(qid, []) if d != pos_id and t != pos_text]
        scores = teacher(query, [pos_text] + [t for _, t in candidates])
        pos_score, cand_scores = scores[0], scores[1:]
        if pos_score < min_positive:
            continue
        kept = [(t, s) for (_, t), s in zip(candidates, cand_scores, strict=True) if s < max_ratio * pos_score]
        kept = kept[:n_negatives]
        if kept:
            out.append(MinedPair(qid, query, pos_text, [t for t, _ in kept], pos_score, [s for _, s in kept]))
    return out


def margin_rows(pairs: Sequence[MinedPair]) -> list[dict[str, Any]]:
    """One (query, positive, negative) row per negative, labeled with the teacher's margin."""
    return [
        {"query": p.query, "positive": p.positive, "negative": n, "label": p.positive_score - s}
        for p in pairs
        for n, s in zip(p.negatives, p.negative_scores, strict=True)
    ]
