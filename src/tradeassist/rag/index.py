"""A BM25 keyword index over chunks, searched on behalf of one tenant.

The tenant filter is part of the search itself: documents the tenant may not read get weight zero
before ranking, so the top k are the best k the tenant is allowed to see. Filtering after taking the
top k would return fewer results, or none, whenever another tenant's documents ranked higher.
`filter_mode="after"` does exactly that, for the drill that plants this fault; never use it otherwise.
"""

from __future__ import annotations

from typing import Literal

import bm25s
import numpy as np

from tradeassist.rag.chunk import Chunk


class BM25Index:
    def __init__(self, chunks: list[Chunk], filter_mode: Literal["inside", "after"] = "inside") -> None:
        self.chunks = chunks
        self.filter_mode = filter_mode
        self._tenants = np.array([c.tenant for c in chunks])
        self._docs = np.array([c.doc_name for c in chunks])
        corpus = bm25s.tokenize([c.text for c in chunks], stopwords="en", show_progress=False)
        self._model = bm25s.BM25()
        self._model.index(corpus, show_progress=False)

    def search(
        self, query: str, tenant: str, k: int = 10, doc_names: set[str] | None = None
    ) -> list[tuple[Chunk, float]]:
        """Top k chunks the tenant may read, optionally only from the named documents (metadata scoping)."""
        allowed = (self._tenants == "public") | (self._tenants == tenant)
        if doc_names is not None:
            allowed &= np.isin(self._docs, list(doc_names))
        mask = allowed.astype(np.float32)
        allowed = int(mask.sum())
        if allowed == 0:
            return []
        query_tokens = bm25s.tokenize([query], stopwords="en", return_ids=False, show_progress=False)
        if self.filter_mode == "after":  # the anti-pattern: rank everyone, take k, then drop
            docs, scores = self._model.retrieve(query_tokens, k=min(k, len(self.chunks)), show_progress=False)
            hits = [(self.chunks[int(i)], float(s)) for i, s in zip(docs[0], scores[0], strict=True) if s > 0]
            return [(c, s) for c, s in hits if c.tenant in ("public", tenant)]
        docs, scores = self._model.retrieve(query_tokens, k=min(k, allowed), weight_mask=mask, show_progress=False)
        return [(self.chunks[int(i)], float(s)) for i, s in zip(docs[0], scores[0], strict=True) if s > 0]
