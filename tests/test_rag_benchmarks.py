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


def test_answer_targets_keep_extractive_numbers_only() -> None:
    from tradeassist.rag.benchmarks import answer_hit_at_k, answer_numbers, answer_targets
    from tradeassist.rag.parse import Page

    assert answer_numbers("$1577.00") == {"1577"}
    assert answer_numbers("It rose 12.5% in FY2022 to $3,410 million") == {"12.5", "3410"}  # the year is dropped
    q = Question("q1", "3M", "D", "10k", "2018", "capex?", "$1577.00", (Evidence("D", 1, "e", "p"),))
    computed = Question("q2", "3M", "D", "10k", "2018", "ratio?", "0.66", (Evidence("D", 1, "e", "p"),))
    parsed = {"D": [Page("D", 0, "cover"), Page("D", 1, "Purchases of PP&E (1,577) (1,373)")]}
    assert answer_targets([q, computed], parsed) == {"q1": {"1577"}}  # 0.66 is computed, not on the page
    assert answer_hit_at_k(["nothing here", "capex was 1,577 million"], {"1577"}, 2) == 1.0
    assert answer_hit_at_k(["nothing here", "capex was 1,577 million"], {"1577"}, 1) == 0.0
    assert answer_hit_at_k(["15770 units"], {"1577"}, 1) == 0.0
    assert answer_hit_at_k(["EPS of $8.70 per share"], {"8.7"}, 1) == 1.0
    assert answer_hit_at_k(["EPS of $8.75 per share"], {"8.7"}, 1) == 0.0
