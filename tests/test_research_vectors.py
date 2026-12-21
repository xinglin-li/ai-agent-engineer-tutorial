"""Precomputed corpus embeddings: the same vectors the tools would compute on demand, without the wait."""

from datetime import date
from pathlib import Path

import numpy as np
import pytest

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


class FailsAfter(FakeEmbedder):
    """Stops partway, like a run whose time limit or session ends mid-corpus."""

    def __init__(self, calls: int) -> None:
        super().__init__(32)
        self.calls = calls

    def encode(self, texts: list[str], *, is_query: bool = False) -> np.ndarray:
        if self.calls == 0:
            raise RuntimeError("session ended")
        self.calls -= 1
        return super().encode(texts, is_query=is_query)


def test_an_interrupted_run_resumes_where_it_stopped(tmp_path: Path) -> None:
    store = _store()
    total = len(store.chunks())
    with pytest.raises(RuntimeError):
        embed_corpus(store, FailsAfter(2), tmp_path / "v", batch_size=5)
    assert not (tmp_path / "v" / "index.json").exists()  # an unfinished matrix is never loaded
    assert '"done": 10' in (tmp_path / "v" / "progress.json").read_text()
    counting = Counting()
    assert embed_corpus(store, counting, tmp_path / "v", batch_size=7) == total
    assert counting.documents == total - 10  # only the rows not yet written
    assert not (tmp_path / "v" / "progress.json").exists()
    embed_corpus(store, FakeEmbedder(32), tmp_path / "full", batch_size=5)
    resumed, full = load_vector_cache(tmp_path / "v"), load_vector_cache(tmp_path / "full")
    for acc in full:
        np.testing.assert_array_equal(resumed[acc], full[acc])


def test_a_finished_corpus_is_not_embedded_again(tmp_path: Path) -> None:
    store = _store()
    embed_corpus(store, FakeEmbedder(32), tmp_path)
    counting = Counting()
    assert embed_corpus(store, counting, tmp_path) == len(store.chunks())
    assert counting.documents == 0


def test_progress_from_a_different_corpus_starts_over(tmp_path: Path) -> None:
    store = _store()
    with pytest.raises(RuntimeError):
        embed_corpus(store, FailsAfter(1), tmp_path, batch_size=5)
    (tmp_path / "progress.json").write_text('{"rows": 999, "done": 5}')
    counting = Counting()
    embed_corpus(store, counting, tmp_path, batch_size=5)
    assert counting.documents == len(store.chunks())
