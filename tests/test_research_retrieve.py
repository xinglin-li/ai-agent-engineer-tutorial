"""Retrieval over the research corpus: filters before scoring, convex fusion of BM25 and dense scores."""

from datetime import date

from tradeassist.rag.dense import FakeEmbedder
from tradeassist.research.retrieve import ResearchIndex
from tradeassist.research.store import ResearchChunk


def _chunk(i: int, ticker: str, filed: date, text: str, tenant: str = "public") -> ResearchChunk:
    return ResearchChunk(
        f"c{i}", f"acc-{ticker}-{filed.year}", ticker, "10-K", filed, "Item 7", False, 0, len(text), text, tenant
    )


CHUNKS = [
    _chunk(0, "AAA", date(2024, 2, 1), "AAA revenue grew on strong iPhone demand in the Americas"),
    _chunk(1, "AAA", date(2025, 2, 1), "AAA revenue grew on strong services demand and pricing"),
    _chunk(2, "BBB", date(2025, 2, 1), "BBB revenue grew on strong cloud demand"),
    _chunk(3, "AAA", date(2025, 3, 1), "AAA analyst note: services margin is the key debate", tenant="harbor"),
    _chunk(4, "AAA", date(2024, 2, 1), "Liquidity and capital resources remained solid with cash"),
]


def test_filters_apply_before_ranking() -> None:
    index = ResearchIndex(CHUNKS, FakeEmbedder(64))
    hits = index.search("revenue demand", tenant="northbrook", as_of=date(2024, 12, 31), tickers=["AAA"], k=5)
    assert {c.chunk_id for c, _ in hits} <= {"c0", "c4"}
    assert hits[0][0].chunk_id == "c0"
    assert all(c.tenant == "public" for c, _ in index.search("services margin", tenant="northbrook", k=5))
    assert "c3" in {c.chunk_id for c, _ in index.search("services margin", tenant="harbor", k=5)}
    assert index.search("revenue", tenant="northbrook", tickers=["ZZZ"]) == []


def test_weight_one_is_bm25_and_weight_zero_is_dense() -> None:
    index = ResearchIndex(CHUNKS, FakeEmbedder(64))
    query = "cloud demand"
    bm25_only = [c.chunk_id for c, _ in index.search(query, tenant="x", k=3, bm25_weight=1.0)]
    dense_only = [c.chunk_id for c, _ in index.search(query, tenant="x", k=3, bm25_weight=0.0)]
    assert bm25_only[0] == "c2"
    expected_dense = sorted(
        (c for c in CHUNKS if c.tenant == "public"),
        key=lambda c: -float(index.vectors[CHUNKS.index(c)] @ index.embedder.encode([query], is_query=True)[0]),
    )
    assert dense_only == [c.chunk_id for c in expected_dense[:3]]
