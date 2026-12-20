"""Combining and refining rankings.

- Reciprocal rank fusion: each document scores the sum of 1 / (k + rank) over the rankings it appears in,
  with k = 60 by convention. It needs only ranks, so BM25 and cosine scores never have to share a scale.
- Reranking: a cross-encoder reads the query and each candidate together and scores the pair; slower
  than embeddings, so it only sees the top candidates from a first-stage retriever.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from tradeassist.rag.chunk import Chunk

Scorer = Callable[[str, list[str]], list[float]]


def rrf(rankings: list[list[str]], k: int = 60) -> list[str]:
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, doc in enumerate(dict.fromkeys(ranking), 1):
            scores[doc] = scores.get(doc, 0.0) + 1.0 / (k + rank)
    return sorted(scores, key=lambda d: -scores[d])


def rerank(query: str, candidates: list[Chunk], scorer: Scorer, top_n: int) -> list[tuple[Chunk, float]]:
    scores = scorer(query, [c.text for c in candidates])
    ranked = sorted(zip(candidates, scores, strict=True), key=lambda pair: -pair[1])
    return ranked[:top_n]


class CrossEncoderScorer:
    """A sentence-transformers cross-encoder as a Scorer (Colab)."""

    def __init__(
        self,
        model_name: str,
        batch_size: int = 32,
        max_length: int = 512,
        model: Any = None,
        model_kwargs: dict[str, Any] | None = None,
    ) -> None:
        if model is None:
            from sentence_transformers import CrossEncoder

            model = CrossEncoder(model_name, max_length=max_length, model_kwargs=model_kwargs or {})
        self.model = model
        self.batch_size = batch_size

    def __call__(self, query: str, texts: list[str]) -> list[float]:
        return [float(s) for s in self.model.predict([(query, t) for t in texts], batch_size=self.batch_size)]
