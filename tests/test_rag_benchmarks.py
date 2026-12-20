"""Benchmark loaders: FinanceBench relevance by page span, FiQA from parquet and TSV."""

from pathlib import Path

import pandas as pd

from tradeassist.rag.benchmarks import financebench_task, load_fiqa
from tradeassist.rag.chunk import Chunk
from tradeassist.rag.corpus import Evidence, Question

Q = Question("q1", "3M", "3M_2018_10K", "10k", "2018", "capex?", "$1577", (Evidence("3M_2018_10K", 59, "e", "p"),))


def test_financebench_relevance_follows_page_spans() -> None:
    chunks = {
        "3M_2018_10K": [
            Chunk("a", "3M_2018_10K", "public", 58, 58, "x"),
            Chunk("b", "3M_2018_10K", "public", 58, 59, "x"),
            Chunk("c", "3M_2018_10K", "public", 59, 60, "x"),
            Chunk("d", "3M_2018_10K", "public", 61, 61, "x"),
        ],
        "AMD_2022_10K": [Chunk("e", "AMD_2022_10K", "public", 59, 59, "x")],  # right page, wrong filing
    }
    queries, qrels, scope = financebench_task([Q], chunks)
    assert queries == {"q1": "capex?"}
    assert qrels == {"q1": {"b": 1, "c": 1}}
    assert scope == {"q1": {"3M_2018_10K"}}


def test_load_fiqa(tmp_path: Path) -> None:
    (tmp_path / "fiqa" / "qrels").mkdir(parents=True)
    pd.DataFrame({"_id": ["d1", "d2"], "title": ["", "T"], "text": ["dividends are taxed", "an ETF"]}).to_parquet(
        tmp_path / "fiqa" / "corpus.parquet"
    )
    pd.DataFrame({"_id": ["q1", "q2"], "text": ["how are dividends taxed", "what is an etf"]}).to_parquet(
        tmp_path / "fiqa" / "queries.parquet"
    )
    (tmp_path / "fiqa" / "qrels" / "test.tsv").write_text("query-id\tcorpus-id\tscore\nq1\td1\t1\n", encoding="utf-8")
    docs, queries, qrels = load_fiqa(tmp_path, split="test")
    assert [d.chunk_id for d in docs] == ["d1", "d2"] and docs[1].text == "T\nan ETF"
    assert queries == {"q1": "how are dividends taxed"}  # only queries that have labels in this split
    assert qrels == {"q1": {"d1": 1}}
