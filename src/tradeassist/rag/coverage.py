"""Before retrieval: is the answer in the knowledge base at all, and in one piece?

Two numbers per question, each a token recall (the share of the evidence's words and numbers found):

- **survives parsing**: FinanceBench's own text of the evidence page against our parsed page. Low means
  the parser lost or mangled the page; no retriever can find text that is not there.
- **in one chunk**: the evidence snippet against the best single chunk that covers its page. Low means
  chunking cut the evidence apart, so no single retrieved chunk holds the whole answer.

Tokens are lowercase words of three characters or more, with commas removed from numbers. Each token of
the label is looked up as a substring of the candidate text with all whitespace removed, so word order
does not matter and labels whose words ran together still match: FinanceBench's own evidence text
sometimes lost its spaces ("CONSOLIDATEDBALANCESHEETS", "accountspayable"), which at first made both
parsers look bad on the same eight questions. Substring lookup is lenient for short numbers, and the
label's extraction can still favor a parser like the one FinanceBench used.
"""

from __future__ import annotations

import re
from statistics import mean
from typing import Any

from tradeassist.rag.chunk import CHUNKERS, Chunk
from tradeassist.rag.corpus import Question
from tradeassist.rag.parse import Page

THRESHOLD = 0.8
WORD = re.compile(r"[a-z0-9]+(?:[,.][a-z0-9]+)*")


def tokens(text: str) -> set[str]:
    out = set()
    for raw in WORD.findall(text.lower()):
        token = raw.replace(",", "")
        if len(token) >= 3:
            out.add(token)
    return out


def _squash(text: str) -> str:
    return re.sub(r"\s+", "", text.lower()).replace(",", "")


def recall(gold: set[str], text: str) -> float:
    """The share of label tokens found in the text, ignoring all whitespace."""
    if not gold:
        return 1.0
    squashed = _squash(text)
    return sum(token in squashed for token in gold) / len(gold)


def parse_fidelity(question: Question, parsed: dict[str, list[Page]]) -> float:
    scores = []
    for e in question.evidence:
        pages = parsed.get(e.doc_name, [])
        text = pages[e.page].text if e.page < len(pages) else ""
        scores.append(recall(tokens(e.full_page or e.text), text))
    return mean(scores)


def best_chunk_recall(question: Question, chunks_by_doc: dict[str, list[Chunk]]) -> float:
    scores = []
    for e in question.evidence:
        gold = tokens(e.text)
        covering = [c for c in chunks_by_doc.get(e.doc_name, []) if c.page_start <= e.page <= c.page_end]
        scores.append(max((recall(gold, c.text) for c in covering), default=0.0))
    return mean(scores)


def coverage_rows(questions: list[Question], parsed: dict[str, list[Page]], chunker: str) -> list[dict[str, Any]]:
    chunks_by_doc = {doc: CHUNKERS[chunker](pages) for doc, pages in parsed.items()}
    rows = []
    for q in questions:
        fidelity = parse_fidelity(q, parsed)
        chunk_recall = best_chunk_recall(q, chunks_by_doc)
        rows.append(
            {
                "id": q.id,
                "doc_name": q.doc_name,
                "fidelity": round(fidelity, 3),
                "chunk_recall": round(chunk_recall, 3),
                "survives_parsing": fidelity >= THRESHOLD,
                "in_one_chunk": chunk_recall >= THRESHOLD,
            }
        )
    return rows


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    n = len(rows)
    return {
        "questions": n,
        "survives_parsing": round(sum(r["survives_parsing"] for r in rows) / n, 3),
        "in_one_chunk": round(sum(r["in_one_chunk"] for r in rows) / n, 3),
        "mean_chunk_recall": round(mean(r["chunk_recall"] for r in rows), 3),
    }
