"""Is the answer in the knowledge base, and in one piece?"""

from tradeassist.rag.chunk import Chunk
from tradeassist.rag.corpus import Evidence, Question
from tradeassist.rag.coverage import best_chunk_recall, coverage_rows, parse_fidelity, recall, summarize, tokens
from tradeassist.rag.parse import Page

EVIDENCE = "Purchases of property, plant and equipment (1,577) (1,373) (1,420)"
PAGE_TEXT = "Cash flows from investing activities\n" + EVIDENCE + "\nProceeds from sale of businesses 846"
Q = Question("q1", "3M", "D", "10k", "2018", "capex?", "$1577", (Evidence("D", 1, EVIDENCE, PAGE_TEXT),))


def test_tokens_normalize_numbers_and_drop_short_words() -> None:
    assert tokens("Capex $1,577.00 in FY2018 of 3M") == {"capex", "1577.00", "fy2018"}
    assert recall({"aa1", "bb2"}, "aa1 only") == 0.5
    assert recall(set(), "x") == 1.0


def test_recall_survives_labels_that_lost_their_spaces() -> None:
    # FinanceBench's evidence text sometimes runs words together ("accountspayable"); our parsers do not.
    assert (
        recall(
            tokens("CONSOLIDATEDBALANCESHEETS accountspayable 4,212"),
            "Consolidated Balance Sheets\nAccounts payable 4,212",
        )
        == 1.0
    )


def test_parse_fidelity_reads_the_evidence_page() -> None:
    good = {"D": [Page("D", 0, "cover"), Page("D", 1, PAGE_TEXT)]}
    garbled = {"D": [Page("D", 0, "cover"), Page("D", 1, "Cash flows from investing activities")]}
    missing = {"D": [Page("D", 0, "cover")]}  # the page did not come out of the parser at all
    assert parse_fidelity(Q, good) == 1.0
    assert parse_fidelity(Q, garbled) < 0.5
    assert parse_fidelity(Q, missing) == 0.0


def test_best_chunk_recall_sees_a_split() -> None:
    whole = [Chunk("c0", "D", "public", 1, 1, PAGE_TEXT)]
    half = len(EVIDENCE) // 2
    split = [Chunk("c0", "D", "public", 1, 1, EVIDENCE[:half]), Chunk("c1", "D", "public", 1, 1, EVIDENCE[half:])]
    elsewhere = [Chunk("c9", "D", "public", 5, 6, PAGE_TEXT)]  # right text, wrong pages: does not count
    assert best_chunk_recall(Q, {"D": whole}) == 1.0
    assert best_chunk_recall(Q, {"D": split}) < 0.8
    assert best_chunk_recall(Q, {"D": elsewhere}) == 0.0


def test_rows_and_summary() -> None:
    parsed = {"D": [Page("D", 0, "cover"), Page("D", 1, PAGE_TEXT)]}
    rows = coverage_rows([Q], parsed, "page")
    assert rows[0]["fidelity"] == 1.0 and rows[0]["in_one_chunk"]
    summary = summarize(rows)
    assert summary == {"questions": 1, "survives_parsing": 1.0, "in_one_chunk": 1.0, "mean_chunk_recall": 1.0}
