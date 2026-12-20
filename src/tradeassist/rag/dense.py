"""Dense retrieval: embed chunks once, embed each query, rank by cosine similarity.

Like the BM25 index, the search masks what the tenant may not read, and anything outside an optional
document filter, before taking the top k. `FakeEmbedder` hashes words into a fixed-size vector so the
plumbing can be tested without a model; `SentenceTransformerEmbedder` loads a real model (Colab).
"""

from __future__ import annotations

import hashlib
import re
from typing import Any, Protocol

import numpy as np

from tradeassist.rag.chunk import Chunk


class Embedder(Protocol):
    def encode(self, texts: list[str], *, is_query: bool = False) -> np.ndarray: ...


class FakeEmbedder:
    """Hashed bag of words with signs, L2-normalized. Texts that share words get similar vectors."""

    def __init__(self, dim: int = 256) -> None:
        self.dim = dim

    def encode(self, texts: list[str], *, is_query: bool = False) -> np.ndarray:
        out = np.zeros((len(texts), self.dim), dtype=np.float32)
        for row, text in enumerate(texts):
            for word in re.findall(r"[a-z0-9]+", text.lower()):
                h = int(hashlib.md5(word.encode()).hexdigest(), 16)
                out[row, h % self.dim] += 1.0 if (h >> 8) & 1 else -1.0
        norms = np.linalg.norm(out, axis=1, keepdims=True)
        return out / np.where(norms == 0, 1.0, norms)


class SentenceTransformerEmbedder:
    """A sentence-transformers model. BGE v1.5 wants an instruction prefix on short queries; newer models
    (Qwen3-Embedding, Harrier) ship named prompts and take `query_prompt_name` instead."""

    def __init__(
        self,
        model_name: str,
        query_prefix: str = "",
        batch_size: int = 64,
        model: Any = None,
        query_prompt_name: str | None = None,
        document_prompt_name: str | None = None,
        model_kwargs: dict[str, Any] | None = None,
    ) -> None:
        if model is None:
            from sentence_transformers import SentenceTransformer

            model = SentenceTransformer(model_name, model_kwargs=model_kwargs or {})
        self.model = model
        self.query_prefix = query_prefix
        self.query_prompt_name = query_prompt_name
        self.document_prompt_name = document_prompt_name  # e.g. EmbeddingGemma-2's "Document"
        self.batch_size = batch_size

    def encode(self, texts: list[str], *, is_query: bool = False) -> np.ndarray:
        extra: dict[str, Any] = {}
        if is_query:
            texts = [self.query_prefix + t for t in texts]
            if self.query_prompt_name:
                extra["prompt_name"] = self.query_prompt_name
        elif self.document_prompt_name:
            extra["prompt_name"] = self.document_prompt_name
        vectors = self.model.encode(
            texts, batch_size=self.batch_size, normalize_embeddings=True, show_progress_bar=False, **extra
        )
        return np.asarray(vectors, dtype=np.float32)


class DenseIndex:
    def __init__(self, chunks: list[Chunk], embedder: Embedder, vectors: np.ndarray | None = None) -> None:
        self.chunks = chunks
        self.embedder = embedder
        self.vectors = vectors if vectors is not None else embedder.encode([c.text for c in chunks])
        self._tenants = np.array([c.tenant for c in chunks])
        self._docs = np.array([c.doc_name for c in chunks])

    def search(
        self, query: str, tenant: str, k: int = 10, doc_names: set[str] | None = None
    ) -> list[tuple[Chunk, float]]:
        allowed = (self._tenants == "public") | (self._tenants == tenant)
        if doc_names is not None:
            allowed &= np.isin(self._docs, list(doc_names))
        if not allowed.any():
            return []
        scores = self.vectors @ self.embedder.encode([query], is_query=True)[0]
        scores = np.where(allowed, scores, -np.inf)
        k = min(k, int(allowed.sum()))
        top = np.argpartition(-scores, k - 1)[:k]
        top = top[np.argsort(-scores[top])]
        return [(self.chunks[int(i)], float(scores[i])) for i in top]
