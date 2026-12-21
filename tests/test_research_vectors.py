"""Precomputed corpus embeddings: the same vectors the tools would compute on demand, without the wait."""

from datetime import date
from pathlib import Path

import numpy as np

from tradeassist.rag.dense import FakeEmbedder
from tradeassist.research.edgar import FilingRef
from tradeassist.research.filing_parse import ParsedFiling, Section
from tradeassist.research.store import CorpusStore
from tradeassist.research.tools import ResearchContext
from tradeassist.research.vectors import embed_corpus, load_vector_cache


class Counting(FakeEmbedder):
    def __init__(self) -> None:
        super().__init__(32)
        self.documents = 0

    def encode(self, texts: list[str], *, is_query: bool = False) -> np.ndarray:
        if not is_query:
            self.documents += len(texts)
        return super().encode(texts, is_query=is_query)


def _store() -> CorpusStore:
    store = CorpusStore()
    for i, ticker in enumerate(["AAPL", "LW"]):
        body = f"Item 7. MD&A\n{ticker} revenue grew because demand rose. " * 120
        ref = FilingRef(
            str(i), ticker, "10-K", f"acc-{i}", date(2024, 1, 1 + i), date(2023, 12, 31), "x.htm", f"https://sec/{i}"
        )
        store.add_filing(ref, ParsedFiling(body, [Section("7", "Item 7. MD&A", 0, len(body))], []))
    return store


def test_the_cache_matches_vectors_computed_on_demand(tmp_path: Path) -> None:
    store = _store()
    n = embed_corpus(store, FakeEmbedder(32), tmp_path, batch_size=5)
    assert n == len(store.chunks())
    cache = load_vector_cache(tmp_path)
    assert set(cache) == {"acc-0", "acc-1"}
    lazy = ResearchContext(tenant="public", as_of=date(2025, 1, 1), store=store, embedder=FakeEmbedder(32))
    lazy.index_for(["acc-0", "acc-1"])
    for acc in ("acc-0", "acc-1"):
        np.testing.assert_allclose(cache[acc], lazy.vector_cache[acc], atol=1e-3)  # stored as float16


def test_a_context_with_the_cache_embeds_no_documents(tmp_path: Path) -> None:
    store = _store()
    embed_corpus(store, FakeEmbedder(32), tmp_path)
    counting = Counting()
    ctx = ResearchContext(
        tenant="public",
        as_of=date(2025, 1, 1),
        store=store,
        embedder=counting,
        vector_cache=load_vector_cache(tmp_path),
    )
    index = ctx.index_for(["acc-1"])
    assert index is not None and index.search("why did revenue grow", tenant="public", k=2)
    assert counting.documents == 0
