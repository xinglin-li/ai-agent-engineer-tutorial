"""Per-tenant research notes, and a BM25 index whose search filters by tenant inside the query."""

import logging

import pytest

from tradeassist.rag.chunk import Chunk
from tradeassist.rag.index import BM25Index
from tradeassist.rag.notes import tenant_notes

FILING = Chunk("3M_2018_10K:p59", "3M_2018_10K", "public", 59, 59, "3M purchases of property plant and equipment 1,577")


def test_notes_belong_to_their_tenant_and_are_deterministic() -> None:
    notes = tenant_notes("harbor", ["3M", "AMD"], seed=1)
    assert [n.tenant for n in notes] == ["harbor", "harbor"]
    assert all("3M" in n.text or "AMD" in n.text for n in notes)
    assert notes == tenant_notes("harbor", ["3M", "AMD"], seed=1)
    assert tenant_notes("northbrook", ["3M"], seed=1)[0].text != notes[0].text


def test_search_never_returns_another_tenants_notes() -> None:
    harbor = tenant_notes("harbor", ["3M"], seed=1)
    north = tenant_notes("northbrook", ["3M"], seed=1)
    index = BM25Index([FILING, *harbor, *north])
    query = harbor[0].text  # the harbor note is the best possible match
    north_hits = [chunk for chunk, _ in index.search(query, "northbrook", k=10)]
    assert harbor[0] not in north_hits
    assert north[0] in north_hits
    assert all(c.tenant in ("public", "northbrook") for c in north_hits)
    assert index.search(query, "harbor", k=1)[0][0] == harbor[0]


def test_public_filings_are_visible_to_everyone() -> None:
    index = BM25Index([FILING, *tenant_notes("harbor", ["AMD"], seed=1)])
    for tenant in ("harbor", "northbrook"):
        assert index.search("property plant equipment 1,577", tenant, k=3)[0][0] == FILING


def test_filtering_after_top_k_loses_results() -> None:
    harbor = tenant_notes("harbor", ["3M", "AMD", "Boeing"], seed=1)
    north = tenant_notes("northbrook", ["3M"], seed=1)
    chunks = [FILING, *harbor, *north]
    query = "Harbor Advisory house view thesis risk"
    inside = BM25Index(chunks).search(query, "northbrook", k=3)
    after = BM25Index(chunks, filter_mode="after").search(query, "northbrook", k=3)
    assert len(after) < len(inside)  # harbor's notes took the top slots, then got dropped
    assert all(c.tenant in ("public", "northbrook") for c, _ in after)


def test_building_an_index_logs_no_debug_lines(caplog: pytest.LogCaptureFixture) -> None:
    # Colab shows debug messages of every library; bm25s sends one per index, and a research run builds hundreds.
    with caplog.at_level(logging.DEBUG):
        BM25Index([FILING])
    assert [r for r in caplog.records if r.name.startswith("bm25s")] == []
