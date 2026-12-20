"""Dense search with tenant and metadata filters before top-k, reciprocal rank fusion, and reranking."""

import numpy as np

from tradeassist.rag.chunk import Chunk
from tradeassist.rag.dense import DenseIndex, FakeEmbedder
from tradeassist.rag.fusion import rerank, rrf
from tradeassist.rag.index import BM25Index


def _c(cid: str, text: str, tenant: str = "public", doc: str = "D1") -> Chunk:
    return Chunk(cid, doc, tenant, 0, 0, text)


CHUNKS = [
    _c("p1", "capital expenditure purchases of property plant and equipment", doc="3M"),
    _c("p2", "net revenue grew on strong cloud demand", doc="AMD"),
    _c("h1", "harbor house view on 3M capital expenditure", tenant="harbor", doc="notes"),
]


def test_fake_embedder_is_deterministic_normalized_and_meaningful() -> None:
    emb = FakeEmbedder()
    a, b, c = emb.encode(["capital expenditure plant", "capital expenditure equipment", "cloud revenue demand"])
    assert np.allclose(emb.encode(["capital expenditure plant"])[0], a)
    assert np.isclose(np.linalg.norm(a), 1.0)
    assert a @ b > a @ c


def test_dense_masks_other_tenants_and_filters_documents_before_top_k() -> None:
    index = DenseIndex(CHUNKS, FakeEmbedder())
    north = [c.chunk_id for c, _ in index.search("harbor house view capital expenditure", "northbrook", k=3)]
    assert "h1" not in north
    assert [c.chunk_id for c, _ in index.search("harbor house view", "harbor", k=1)] == ["h1"]
    scoped = [c.chunk_id for c, _ in index.search("capital expenditure", "northbrook", k=3, doc_names={"AMD"})]
    assert scoped == ["p2"]
    assert DenseIndex([CHUNKS[2]], FakeEmbedder()).search("anything", "northbrook", k=5) == []


def test_bm25_takes_the_same_document_filter() -> None:
    index = BM25Index(CHUNKS)
    scoped = [c.chunk_id for c, _ in index.search("capital expenditure revenue", "northbrook", k=3, doc_names={"AMD"})]
    assert scoped == ["p2"]


def test_rrf_handles_uneven_rankings() -> None:
    assert rrf([["a", "b", "c"], ["b"]]) == ["b", "a", "c"]
    assert rrf([[], ["x"]]) == ["x"]


def test_rerank_orders_by_the_scorer_and_keeps_top_n() -> None:
    def scorer(query: str, texts: list[str]) -> list[float]:
        return [float(len(t)) for t in texts]  # longer text wins, for the test

    ranked = rerank("q", CHUNKS, scorer, top_n=2)
    assert [c.chunk_id for c, _ in ranked] == ["p1", "h1"]


def test_sentence_transformer_embedder_uses_prompt_names() -> None:
    from tradeassist.rag.dense import SentenceTransformerEmbedder

    class Model:
        def __init__(self) -> None:
            self.calls: list[dict[str, object]] = []

        def encode(self, texts: list[str], **kwargs: object) -> np.ndarray:
            self.calls.append({"texts": texts, **kwargs})
            return np.ones((len(texts), 4), dtype=np.float32) / 2

    model = Model()
    emb = SentenceTransformerEmbedder("m", query_prompt_name="web_search_query", model=model)
    emb.encode(["what is capex"], is_query=True)
    emb.encode(["a document"])
    assert model.calls[0]["prompt_name"] == "web_search_query" and model.calls[0]["texts"] == ["what is capex"]
    assert "prompt_name" not in model.calls[1]


def test_sentence_transformer_embedder_uses_a_document_prompt() -> None:
    from tradeassist.rag.dense import SentenceTransformerEmbedder

    class Model:
        def __init__(self) -> None:
            self.calls: list[dict[str, object]] = []

        def encode(self, texts: list[str], **kwargs: object) -> np.ndarray:
            self.calls.append(dict(kwargs))
            return np.ones((len(texts), 4), dtype=np.float32) / 2

    model = Model()
    emb = SentenceTransformerEmbedder(
        "m", query_prompt_name="SearchQuery", document_prompt_name="Document", model=model
    )
    emb.encode(["q"], is_query=True)
    emb.encode(["d"])
    assert model.calls[0]["prompt_name"] == "SearchQuery" and model.calls[1]["prompt_name"] == "Document"
