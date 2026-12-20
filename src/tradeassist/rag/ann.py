"""Vector indexes: the exact answer and the approximate ones, measured against it.

- Flat (FAISS): compares the query with every vector. Exact; cost grows with the corpus.
- HNSW (FAISS, USearch): a layered graph. `m` = links per node, `ef_construction` = search width while
  building, `set_width(ef_search)` = search width per query: wider is slower and closer to exact.
- IVF (FAISS): vectors clustered into `nlist` lists; a query scans the `set_width(nprobe)` nearest lists.
- IVF-PQ (FAISS): IVF with each vector compressed to `m` bytes. Much less memory, some recall lost.

`ann_recall` is the share of the exact top k that the approximate index returns: measure it before
looking at the end-task metric, so a retrieval change and an index change are not confused.

Filtered search (only one tenant's vectors) has three strategies here: `post` searches everything and
drops what the tenant may not see (a small tenant gets almost nothing back), `inside` passes the allowed
ids to FAISS so the search skips the rest, and `partition` searches an index built for that tenant alone.
`inside` on HNSW has its own trap: with a very selective filter the graph walk meets too few allowed
nodes and returns fewer than k unless efSearch is raised a lot, which is why vector databases plan the
query and fall back to exact search over the allowed set when it is small. USearch's Python API (2.26)
has no filtered search, so `inside` is FAISS-only.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any, Literal

import faiss
import numpy as np


class FaissIndex:
    def __init__(self, name: str, built: Any, build_seconds: float) -> None:
        self.name = name
        self.index, self._keep = built if isinstance(built, tuple) else (built, None)  # keep IVF quantizers alive
        self.build_seconds = build_seconds
        self._width: int | None = None

    def set_width(self, width: int) -> None:
        """efSearch for HNSW, nprobe for IVF; ignored for Flat."""
        self._width = width
        if hasattr(self.index, "hnsw"):
            self.index.hnsw.efSearch = width
        elif hasattr(self.index, "nprobe"):
            self.index.nprobe = width

    def _params(self, selector: Any) -> Any:
        params: Any
        if hasattr(self.index, "hnsw"):
            params = faiss.SearchParametersHNSW()
            params.efSearch = self.index.hnsw.efSearch
        elif hasattr(self.index, "nprobe"):
            params = faiss.SearchParametersIVF()
            params.nprobe = self.index.nprobe
        else:
            params = faiss.SearchParameters()
        params.sel = selector
        return params

    def search(self, queries: np.ndarray, k: int, allowed_ids: np.ndarray | None = None) -> np.ndarray:
        if allowed_ids is None:
            return np.asarray(self.index.search(queries, k)[1])
        selector = faiss.IDSelectorBatch(allowed_ids.astype(np.int64))
        return np.asarray(self.index.search(queries, k, params=self._params(selector))[1])

    def memory_bytes(self) -> int:
        return int(faiss.serialize_index(self.index).nbytes)


class UsearchIndex:
    def __init__(self, name: str, index: Any, build_seconds: float) -> None:
        self.name = name
        self.index = index
        self.build_seconds = build_seconds

    def set_width(self, width: int) -> None:
        self.index.expansion_search = width

    def search(self, queries: np.ndarray, k: int, allowed_ids: np.ndarray | None = None) -> np.ndarray:
        if allowed_ids is not None:
            raise NotImplementedError("USearch's Python API has no filtered search; use post or partition")
        matches = self.index.search(queries, k, threads=1)
        keys = np.asarray(matches.keys, dtype=np.int64)
        return keys if keys.ndim == 2 else keys[None, :]

    def memory_bytes(self) -> int:
        return int(self.index.memory_usage)


AnnIndex = FaissIndex | UsearchIndex


def _timed(build: Callable[[], Any]) -> tuple[Any, float]:
    start = time.perf_counter()
    index = build()
    return index, time.perf_counter() - start


def faiss_flat(vectors: np.ndarray) -> FaissIndex:
    def build() -> Any:
        index = faiss.IndexFlatIP(vectors.shape[1])
        index.add(vectors)
        return index

    return FaissIndex("faiss flat", *_timed(build))


def faiss_hnsw(vectors: np.ndarray, m: int = 32, ef_construction: int = 200) -> FaissIndex:
    def build() -> Any:
        index = faiss.IndexHNSWFlat(vectors.shape[1], m, faiss.METRIC_INNER_PRODUCT)
        index.hnsw.efConstruction = ef_construction
        index.add(vectors)
        return index

    return FaissIndex(f"faiss hnsw m={m}", *_timed(build))


def faiss_ivf(vectors: np.ndarray, nlist: int = 256) -> FaissIndex:
    def build() -> Any:
        quantizer = faiss.IndexFlatIP(vectors.shape[1])
        index = faiss.IndexIVFFlat(quantizer, vectors.shape[1], nlist, faiss.METRIC_INNER_PRODUCT)
        index.train(vectors)
        index.add(vectors)
        return index, quantizer

    return FaissIndex(f"faiss ivf nlist={nlist}", *_timed(build))


def faiss_ivfpq(vectors: np.ndarray, nlist: int = 256, m: int = 48, nbits: int = 8) -> FaissIndex:
    def build() -> Any:
        quantizer = faiss.IndexFlatIP(vectors.shape[1])
        index = faiss.IndexIVFPQ(quantizer, vectors.shape[1], nlist, m, nbits, faiss.METRIC_INNER_PRODUCT)
        index.train(vectors)
        index.add(vectors)
        return index, quantizer

    return FaissIndex(f"faiss ivfpq nlist={nlist} m={m}", *_timed(build))


def usearch_hnsw(vectors: np.ndarray, m: int = 32, ef_construction: int = 200, dtype: str = "f32") -> UsearchIndex:
    from usearch.index import Index

    def build() -> Any:
        index = Index(ndim=vectors.shape[1], metric="ip", dtype=dtype, connectivity=m, expansion_add=ef_construction)
        index.add(np.arange(len(vectors)), vectors, threads=1)
        return index

    return UsearchIndex(f"usearch hnsw m={m} {dtype}", *_timed(build))


def ann_recall(approx: np.ndarray, exact: np.ndarray, k: int) -> float:
    """Mean over queries of |approximate top k ∩ exact top k| / k. Padding ids (-1) never match."""
    hits = [len(set(a[:k].tolist()) & set(e[:k].tolist()) - {-1}) for a, e in zip(approx, exact, strict=True)]
    return float(np.mean(hits)) / k


def latency_ms(index: AnnIndex, queries: np.ndarray, k: int) -> dict[str, float]:
    """Single-query, single-thread latency in milliseconds: median and 99th percentile."""
    faiss.omp_set_num_threads(1)
    times = []
    for q in queries:
        start = time.perf_counter()
        index.search(q[None, :], k)
        times.append((time.perf_counter() - start) * 1000)
    return {"p50": float(np.percentile(times, 50)), "p99": float(np.percentile(times, 99))}


def filtered_search(
    index: AnnIndex,
    vectors: np.ndarray,
    queries: np.ndarray,
    k: int,
    allowed: np.ndarray,
    strategy: Literal["post", "inside", "partition"],
    oversample: int = 1,
) -> np.ndarray:
    """Top k among the allowed vectors only. Missing results are padded with -1."""
    allowed_ids = np.flatnonzero(allowed)
    if strategy == "inside":
        return index.search(queries, k, allowed_ids=allowed_ids)
    if strategy == "partition":
        sub = faiss.IndexFlatIP(vectors.shape[1])  # small enough to search exactly
        sub.add(vectors[allowed_ids])
        local = np.asarray(sub.search(queries, k)[1])
        return np.where(local >= 0, allowed_ids[np.clip(local, 0, None)], -1)
    ids = index.search(queries, k * oversample)
    out = np.full((len(queries), k), -1, dtype=np.int64)
    for row, found in enumerate(ids):
        keep = [i for i in found if i >= 0 and allowed[i]][:k]
        out[row, : len(keep)] = keep
    return out
