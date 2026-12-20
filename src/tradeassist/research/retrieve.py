"""Exact retrieval over the research corpus: filters first, then a convex fusion of BM25 and cosine scores.

At this corpus size (hundreds of thousands of chunks) exact search costs tens of milliseconds, so there is
no approximate index and no vector database. Filters (tenant, company, filing, as-of date) are boolean masks
applied before scoring, so the top k are always the best k the caller may see. Fusion: both score lists are
min-max normalized over the allowed chunks, then mixed as w * bm25 + (1 - w) * dense; w is tuned on a
development split rather than fixed (equal-weight reciprocal rank fusion is the reported baseline).
"""

from __future__ import annotations

from datetime import date

import bm25s
import numpy as np

from tradeassist.rag.dense import Embedder
from tradeassist.research.store import ResearchChunk


def _minmax(x: np.ndarray) -> np.ndarray:
    lo, hi = float(x.min()), float(x.max())
    return np.zeros_like(x) if hi <= lo else (x - lo) / (hi - lo)


class ResearchIndex:
    def __init__(
        self,
        chunks: list[ResearchChunk],
        embedder: Embedder,
        vectors: np.ndarray | None = None,
        bm25_weight: float = 0.3,
    ) -> None:
        self.chunks = chunks
        self.embedder = embedder
        self.bm25_weight = bm25_weight
        texts = [c.text for c in chunks]
        self.vectors = vectors if vectors is not None else embedder.encode(texts)
        self._bm25 = bm25s.BM25()
        self._bm25.index(bm25s.tokenize(texts, stopwords="en", show_progress=False), show_progress=False)
        self._tenants = np.array([c.tenant for c in chunks])
        self._tickers = np.array([c.ticker for c in chunks])
        self._accessions = np.array([c.accession for c in chunks])
        self._filed = np.array([np.datetime64(c.filed) for c in chunks])

    def _mask(
        self, tenant: str, as_of: date | None, tickers: list[str] | None, accessions: list[str] | None
    ) -> np.ndarray:
        mask = (self._tenants == "public") | (self._tenants == tenant)
        if tickers:
            mask &= np.isin(self._tickers, [t.upper() for t in tickers])
        if accessions:
            mask &= np.isin(self._accessions, list(accessions))
        if as_of is not None:
            mask &= self._filed <= np.datetime64(as_of)
        return np.asarray(mask, dtype=bool)

    def search(
        self,
        query: str,
        tenant: str,
        as_of: date | None = None,
        tickers: list[str] | None = None,
        accessions: list[str] | None = None,
        k: int = 8,
        bm25_weight: float | None = None,
    ) -> list[tuple[ResearchChunk, float]]:
        mask = self._mask(tenant, as_of, tickers, accessions)
        allowed = np.flatnonzero(mask)
        if allowed.size == 0:
            return []
        w = self.bm25_weight if bm25_weight is None else bm25_weight
        tokens = bm25s.tokenize([query], stopwords="en", return_ids=False, show_progress=False)[0]
        bm25 = (
            np.asarray(self._bm25.get_scores(tokens), dtype=np.float32)[allowed] if tokens else np.zeros(allowed.size)
        )
        dense = self.vectors[allowed] @ self.embedder.encode([query], is_query=True)[0]
        fused = w * _minmax(bm25) + (1 - w) * _minmax(np.asarray(dense, dtype=np.float32))
        k = min(k, allowed.size)
        top = np.argpartition(-fused, k - 1)[:k]
        top = top[np.argsort(-fused[top], kind="stable")]
        return [(self.chunks[int(allowed[i])], float(fused[i])) for i in top]
