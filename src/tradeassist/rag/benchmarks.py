"""The two retrieval benchmarks, as queries, relevance labels and (for FinanceBench) a document scope.

- FinanceBench: a chunk is relevant when it belongs to the evidence filing and its page span covers an
  evidence page. The scope is the question's own filing: a real system knows the company and period from
  the question or the user's context and can filter on that metadata before searching.
- FiQA (BEIR): about 57,600 short forum answers; relevance labels from the dataset, for one split.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from tradeassist.rag.chunk import Chunk
from tradeassist.rag.corpus import Question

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
