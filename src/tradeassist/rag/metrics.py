"""Retrieval metrics per query, and a paired comparison of two systems on the same queries.

- recall@k: the share of relevant documents found in the top k.
- hit@k: 1 if any relevant document is in the top k (FinanceBench, where one page answers the question).
- MRR: 1 / rank of the first relevant document.
- nDCG@k: discounted gain, (2^rel - 1) / log2(rank + 1), divided by the best possible ordering.

A ranking may repeat an id (overlapping chunks of one page); each id counts once, at its first rank.
Queries with no relevant documents are skipped and reported, not scored as zero.
"""

from __future__ import annotations

import math
import random
from collections.abc import Mapping
from statistics import mean
from typing import Any


def _dedupe(ranked: list[str]) -> list[str]:
    return list(dict.fromkeys(ranked))


def recall_at_k(ranked: list[str], relevant: set[str] | Mapping[str, float], k: int) -> float:
    rel = set(relevant)
    return len(rel & set(_dedupe(ranked)[:k])) / len(rel) if rel else 0.0


def hit_at_k(ranked: list[str], relevant: set[str] | Mapping[str, float], k: int) -> float:
    return float(bool(set(relevant) & set(_dedupe(ranked)[:k])))


def mrr(ranked: list[str], relevant: set[str] | Mapping[str, float]) -> float:
    rel = set(relevant)
    return next((1 / rank for rank, doc in enumerate(_dedupe(ranked), 1) if doc in rel), 0.0)


def ndcg_at_k(ranked: list[str], relevant: Mapping[str, float], k: int) -> float:
    gains = [2 ** relevant.get(doc, 0) - 1 for doc in _dedupe(ranked)[:k]]
    dcg = sum(g / math.log2(i + 2) for i, g in enumerate(gains))
    ideal = sorted((2**r - 1 for r in relevant.values()), reverse=True)[:k]
    idcg = sum(g / math.log2(i + 2) for i, g in enumerate(ideal))
    return dcg / idcg if idcg else 0.0


def evaluate(
    rankings: Mapping[str, list[str]], qrels: Mapping[str, Mapping[str, float]], ks: tuple[int, ...] = (1, 5, 10)
) -> tuple[dict[str, dict[str, float]], list[str]]:
    """Per-query metrics, and the ids of queries skipped for having no relevant documents."""
    scores: dict[str, dict[str, float]] = {}
    skipped = []
    for qid, ranked in rankings.items():
        rel = {d: r for d, r in qrels.get(qid, {}).items() if r > 0}
        if not rel:
            skipped.append(qid)
            continue
        row = {f"recall@{k}": recall_at_k(ranked, rel, k) for k in ks}
        row |= {f"hit@{k}": hit_at_k(ranked, rel, k) for k in ks}
        row["mrr"] = mrr(ranked, rel)
        row["ndcg@10"] = ndcg_at_k(ranked, rel, 10)
        scores[qid] = row
    return scores, skipped


def average(scores: Mapping[str, Mapping[str, float]]) -> dict[str, float]:
    metrics = next(iter(scores.values())).keys() if scores else []
    return {m: round(mean(s[m] for s in scores.values()), 4) for m in metrics}


def _sign_test(wins: int, losses: int) -> float:
    n = wins + losses
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(min(wins, losses) + 1)) / 2**n
    return min(1.0, 2 * tail)


def paired(a: Mapping[str, float], b: Mapping[str, float], n_boot: int = 2000, seed: int = 0) -> dict[str, Any]:
    """Compare system a with system b on the queries both scored: mean difference a - b, a 95% bootstrap
    interval for it, wins, losses and ties, and an exact two-sided sign test on the non-ties."""
    qids = sorted(set(a) & set(b))
    diffs = [a[q] - b[q] for q in qids]
    wins, losses = sum(d > 0 for d in diffs), sum(d < 0 for d in diffs)
    rng = random.Random(seed)
    boots = sorted(mean(rng.choices(diffs, k=len(diffs))) for _ in range(n_boot)) if diffs else [0.0]
    return {
        "n": len(diffs),
        "mean_diff": round(mean(diffs), 4) if diffs else 0.0,
        "ci_low": round(boots[int(0.025 * (len(boots) - 1))], 4),
        "ci_high": round(boots[int(0.975 * (len(boots) - 1))], 4),
        "wins": wins,
        "losses": losses,
        "ties": len(diffs) - wins - losses,
        "sign_p": _sign_test(wins, losses),
    }
