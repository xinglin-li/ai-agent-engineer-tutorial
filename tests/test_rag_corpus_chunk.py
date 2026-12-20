"""Loading FinanceBench questions, and the three chunkers."""

import json
from pathlib import Path

from tradeassist.rag.chunk import CHUNKERS, chunk_fixed, chunk_pages, chunk_paragraphs
from tradeassist.rag.corpus import doc_meta, load_questions
from tradeassist.rag.parse import Page

ROW = {
    "financebench_id": "fb_1",
    "company": "3M",
    "doc_name": "3M_2018_10K",
    "doc_type": "10k",
    "doc_period": 2018,
    "question": "What is the FY2018 capital expenditure?",
    "answer": "$1577.00",
    "evidence": [
        {
            "doc_name": "3M_2018_10K",
            "evidence_page_num": "59",
            "evidence_text": "capex 1,577",
            "evidence_text_full_page": "page text",
        }
    ],
}


def test_load_questions(tmp_path: Path) -> None:
    path = tmp_path / "q.jsonl"
    path.write_text(json.dumps(ROW) + "\n" + json.dumps({**ROW, "financebench_id": "fb_2"}) + "\n", encoding="utf-8")
    questions = load_questions(path)
    assert [q.id for q in questions] == ["fb_1", "fb_2"]
    q = questions[0]
    assert (q.company, q.doc_type, q.period, q.answer) == ("3M", "10k", "2018", "$1577.00")
    assert q.evidence[0].page == 59 and q.evidence[0].text == "capex 1,577"
    assert doc_meta(questions)["3M_2018_10K"] == {"company": "3M", "doc_type": "10k", "period": "2018"}


PAGES = [
    Page("D", 0, "Alpha one.\n\nAlpha two is longer than alpha one."),
    Page("D", 1, ""),
    Page("D", 2, "Gamma " * 400),
]


def test_chunk_pages_keeps_spans_and_skips_blank_pages() -> None:
    chunks = chunk_pages(PAGES)
    assert [(c.page_start, c.page_end) for c in chunks] == [(0, 0), (2, 2)]
    assert all(c.tenant == "public" and c.doc_name == "D" for c in chunks)


def test_chunk_fixed_overlaps_and_tracks_pages() -> None:
    chunks = chunk_fixed(PAGES, size=1500, overlap=200)
    assert all(len(c.text) <= 1500 for c in chunks)
    assert chunks[0].page_start == 0 and chunks[-1].page_end == 2
    assert chunks[1].text[:200] == chunks[0].text[-200:]  # the overlap


def test_chunk_paragraphs_stays_on_one_page() -> None:
    chunks = chunk_paragraphs(PAGES, target=1200)
    assert all(c.page_start == c.page_end for c in chunks)
    assert chunks[0].text.startswith("Alpha one.") and "Alpha two" in chunks[0].text


def test_every_chunker_covers_the_text_with_unique_ids() -> None:
    for name, chunker in CHUNKERS.items():
        chunks = chunker(PAGES)
        assert chunks and all(c.text.strip() for c in chunks), name
        assert len({c.chunk_id for c in chunks}) == len(chunks), name
        joined = " ".join(c.text for c in chunks)
        assert "Alpha two" in joined and "Gamma" in joined, name
