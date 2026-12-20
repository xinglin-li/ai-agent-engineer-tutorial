"""Approximate nearest-neighbor indexes against the exact answer, and filtered search strategies."""

import numpy as np
import pytest

pytest.importorskip("faiss", reason="install the optional [ann] extra")
pytest.importorskip("usearch", reason="install the optional [ann] extra")

from tradeassist.rag.ann import (  # noqa: E402
    ann_recall,
    faiss_flat,
    faiss_hnsw,
    faiss_ivf,
    faiss_ivfpq,
    filtered_search,
    usearch_hnsw,
)


@pytest.fixture(scope="module")
def data() -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(0)
    centers = rng.standard_normal((40, 32))
    x = (centers[rng.integers(0, 40, 4000)] + 0.3 * rng.standard_normal((4000, 32))).astype(np.float32)
    x /= np.linalg.norm(x, axis=1, keepdims=True)
    q = x[rng.choice(4000, 100, replace=False)] + 0.05 * rng.standard_normal((100, 32)).astype(np.float32)
    q /= np.linalg.norm(q, axis=1, keepdims=True)
    return x, q.astype(np.float32)


def _exact(x: np.ndarray, q: np.ndarray, k: int) -> np.ndarray:
    return np.argsort(-(q @ x.T), axis=1)[:, :k]


def test_flat_is_exact(data: tuple[np.ndarray, np.ndarray]) -> None:
    x, q = data
    assert ann_recall(faiss_flat(x).search(q, 10), _exact(x, q, 10), 10) == 1.0


def test_approximate_indexes_recall_most_of_the_exact_top_10(data: tuple[np.ndarray, np.ndarray]) -> None:
    x, q = data
    exact = _exact(x, q, 10)
    hnsw = faiss_hnsw(x, m=16, ef_construction=100)
    hnsw.set_width(64)
    assert ann_recall(hnsw.search(q, 10), exact, 10) > 0.9
    ivf = faiss_ivf(x, nlist=32)
    ivf.set_width(32)  # probing every list is exact
    assert ann_recall(ivf.search(q, 10), exact, 10) == 1.0
    ivf.set_width(1)
    assert ann_recall(ivf.search(q, 10), exact, 10) < 1.0
    pq = faiss_ivfpq(x, nlist=32, m=8)
    pq.set_width(32)
    assert 0.3 < ann_recall(pq.search(q, 10), exact, 10) < 1.0  # compression costs recall
    us = usearch_hnsw(x, m=16, ef_construction=100)
    us.set_width(64)
    assert ann_recall(us.search(q, 10), exact, 10) > 0.9
    assert us.memory_bytes() > 0 and hnsw.memory_bytes() > pq.memory_bytes()


def test_filtering_after_top_k_starves_a_small_tenant(data: tuple[np.ndarray, np.ndarray]) -> None:
    x, q = data
    allowed = np.zeros(len(x), dtype=bool)
    allowed[::50] = True  # a tenant that owns 2% of the documents
    exact = np.array([np.flatnonzero(allowed)[np.argsort(-(x[allowed] @ v))[:10]] for v in q])
    hnsw = faiss_hnsw(x, m=16, ef_construction=100)
    hnsw.set_width(64)
    post = filtered_search(hnsw, x, q, 10, allowed, strategy="post", oversample=1)
    assert (post >= 0).sum(axis=1).mean() < 2  # almost nothing left after dropping other tenants
    inside = filtered_search(hnsw, x, q, 10, allowed, strategy="inside")
    assert (inside >= 0).sum(axis=1).mean() < 9  # the graph walk meets too few allowed nodes at ef=64
    assert np.isin(inside[inside >= 0], np.flatnonzero(allowed)).all()
    hnsw.set_width(2000)
    assert ann_recall(filtered_search(hnsw, x, q, 10, allowed, strategy="inside"), exact, 10) > 0.9
    flat_inside = filtered_search(faiss_flat(x), x, q, 10, allowed, strategy="inside")
    assert ann_recall(flat_inside, exact, 10) == 1.0  # exact search over the allowed set
    assert ann_recall(filtered_search(hnsw, x, q, 10, allowed, strategy="partition"), exact, 10) == 1.0
