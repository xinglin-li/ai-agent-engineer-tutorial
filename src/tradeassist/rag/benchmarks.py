"""The two retrieval benchmarks, as queries, relevance labels and (for FinanceBench) a document scope.

- FinanceBench: a chunk is relevant when it belongs to the evidence filing and its page span covers an
  evidence page. The scope is the question's own filing: a real system knows the company and period from
  the question or the user's context and can filter on that metadata before searching.
- FiQA (BEIR): about 57,600 short forum answers; relevance labels from the dataset, for one split.

Both label sets are sparse: FinanceBench marks one evidence page for 115 of its 150 questions, while a figure
in a filing usually appears on several pages (the statement, the discussion, the notes); FiQA counts only the
answers posted under a question (2.6 on average). `answer_targets` and `answer_hit_at_k` give a second,
label-free check for FinanceBench: does a retrieved chunk contain the answer's number at all?
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

from tradeassist.rag.chunk import Chunk
from tradeassist.rag.corpus import Question
from tradeassist.rag.parse import Page

Qrels = dict[str, dict[str, int]]


def financebench_task(
    questions: list[Question], chunks_by_doc: dict[str, list[Chunk]]
) -> tuple[dict[str, str], Qrels, dict[str, set[str]]]:
    queries, qrels, scope = {}, {}, {}
    for q in questions:
        relevant = {
            c.chunk_id: 1
            for e in q.evidence
            for c in chunks_by_doc.get(e.doc_name, [])
            if c.page_start <= e.page <= c.page_end
        }
        queries[q.id] = q.question
        qrels[q.id] = relevant
        scope[q.id] = {e.doc_name for e in q.evidence}
    return queries, qrels, scope


def load_fiqa(raw: Path, split: str = "test") -> tuple[list[Chunk], dict[str, str], Qrels]:
    base = raw / "fiqa"
    corpus = pd.read_parquet(base / "corpus.parquet")
    docs = [  # zip the columns: itertuples renames columns that start with an underscore, like _id
        Chunk(str(doc_id), str(doc_id), "public", 0, 0, f"{title}\n{text}" if title else str(text))
        for doc_id, title, text in zip(corpus["_id"], corpus["title"], corpus["text"], strict=True)
    ]
    labels = pd.read_csv(base / "qrels" / f"{split}.tsv", sep="\t", dtype=str)
    qrels: Qrels = {}
    for row in labels.itertuples(index=False):
        qrels.setdefault(str(row[0]), {})[str(row[1])] = int(row[2])
    all_queries = pd.read_parquet(base / "queries.parquet")
    queries = {
        str(qid): str(text)
        for qid, text in zip(all_queries["_id"], all_queries["text"], strict=True)
        if str(qid) in qrels
    }
    return docs, queries, qrels


NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")


def _squash(text: str) -> str:
    return re.sub(r"\s+", "", text).replace(",", "")


def answer_numbers(answer: str) -> set[str]:
    """Numbers in an answer, commas and trailing zero decimals removed; years (1900 to 2100) dropped."""
    out = set()
    for raw in NUMBER.findall(answer):
        number = raw.replace(",", "")
        if "." in number:
            number = number.rstrip("0").rstrip(".")
        if len(number.replace(".", "")) < 2 or (len(number) == 4 and number.isdigit() and 1900 <= int(number) <= 2100):
            continue
        out.add(number)
    return out


def _has_number(text: str, number: str) -> bool:
    tail = r"0*" if "." in number else r"(?:\.0+)?"  # 8.7 matches 8.70; 1577 matches 1,577.00
    return re.search(rf"(?<![\d.]){re.escape(number)}{tail}(?![\d])", _squash(text)) is not None


def answer_targets(questions: list[Question], parsed: dict[str, list[Page]]) -> dict[str, set[str]]:
    """For each question, the answer's numbers that appear verbatim on an evidence page.

    Only these questions get an answer check: a number that was computed (a ratio, a sum) is not on any page,
    so its absence from a chunk says nothing about retrieval.
    """
    targets = {}
    for q in questions:
        pages = [parsed.get(e.doc_name, []) for e in q.evidence]
        texts = [p[e.page].text for p, e in zip(pages, q.evidence, strict=True) if e.page < len(p)]
        found = {n for n in answer_numbers(q.answer) if any(_has_number(t, n) for t in texts)}
        if found:
            targets[q.id] = found
    return targets


def answer_hit_at_k(ranked_texts: list[str], targets: set[str], k: int) -> float:
    """1 if any of the top k texts contains one of the target numbers, as a whole number."""
    return float(any(_has_number(t, n) for t in ranked_texts[:k] for n in targets))
