"""Corpus store: point-in-time filings and facts, section-aware chunks, tables split with their header, tenants."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import pytest

from tradeassist.research.edgar import FilingRef
from tradeassist.research.filing_parse import ParsedFiling, Section, Table
from tradeassist.research.store import CorpusStore, chunk_filing


def _ref(accession: str, filed: date, ticker: str = "AAA", form: str = "10-K") -> FilingRef:
    return FilingRef("0000000001", ticker, form, accession, filed, None, "doc.htm", f"https://x/{accession}.htm")


def _parsed(body: str, title: str = "Item 7. MD&A") -> ParsedFiling:
    text = title + "\n" + body
    return ParsedFiling(text, [Section("7", title, 0, len(text))], [])


def _facts(entries: list[dict[str, object]]) -> dict[str, object]:
    return {"facts": {"us-gaap": {"Revenues": {"units": {"USD": entries}}}}}


def test_filings_and_chunks_respect_the_as_of_date() -> None:
    store = CorpusStore()
    store.add_filing(_ref("a-2024", date(2024, 2, 1)), _parsed("Older year. " * 50))
    store.add_filing(_ref("a-2025", date(2025, 2, 1)), _parsed("Newer year. " * 50))
    assert [f.accession for f in store.filings("AAA", as_of=date(2024, 12, 31))] == ["a-2024"]
    assert [f.accession for f in store.filings("AAA")] == ["a-2025", "a-2024"]
    assert {c.accession for c in store.chunks(tickers=["AAA"], as_of=date(2024, 12, 31))} == {"a-2024"}
    first = store.chunks(tickers=["AAA"])[0]
    assert first.text.startswith("AAA 10-K filed 2025-02-01 | Item 7. MD&A\n")


def test_first_reported_and_restated_facts() -> None:
    store = CorpusStore()
    original = {
        "start": "2023-01-01",
        "end": "2023-12-31",
        "val": 100,
        "accn": "a-2024",
        "fy": 2023,
        "fp": "FY",
        "form": "10-K",
        "filed": "2024-02-01",
    }
    restated = dict(original, val=110, accn="a-2025", fy=2024, filed="2025-02-01")
    quarter = dict(original, start="2023-10-01", val=30, fp="Q4")
    assert store.add_facts("0000000001", "AAA", _facts([original, restated, quarter])) == 3
    end = date(2023, 12, 31)
    early = store.fact("AAA", "Revenues", end, annual=True, as_of=date(2024, 6, 30))
    assert early is not None and early.value == 100 and early.filed == date(2024, 2, 1)
    latest = store.fact("AAA", "Revenues", end, annual=True, first_reported=False)
    assert latest is not None and latest.value == 110
    q4 = store.fact("AAA", "Revenues", end, annual=False)
    assert q4 is not None and q4.value == 30
    assert store.fact("AAA", "Revenues", end, annual=True, as_of=date(2024, 1, 1)) is None  # not filed yet


def test_large_tables_split_by_rows_and_keep_their_header() -> None:
    header = "| Segment | 2025 | 2024 |\n|---|---|---|"
    rows = "\n".join(f"| Segment number {i} with a long name | {i * 1000:,} | {i * 900:,} |" for i in range(200))
    table = header + "\n" + rows
    text = "Item 8. Financial Statements\nRevenue by segment:\n" + table
    start = text.index(table)
    parsed = ParsedFiling(
        text,
        [Section("8", "Item 8. Financial Statements", 0, len(text))],
        [Table(start, len(text), table, "Revenue by segment:")],
    )
    chunks = chunk_filing(_ref("t-1", date(2025, 2, 1)), parsed, "public", table_max=4000)
    table_chunks = [c for c in chunks if c.is_table]
    assert len(table_chunks) >= 3
    assert all("| Segment | 2025 | 2024 |" in c.text and "Revenue by segment:" in c.text for c in table_chunks)
    assert all(len(c.text) < 4600 for c in table_chunks)
    joined = "\n".join(c.text for c in table_chunks)
    assert all(f"Segment number {i} " in joined for i in (0, 99, 199))


def test_tenant_notes_stay_in_their_tenant() -> None:
    store = CorpusStore()
    store.add_filing(_ref("pub", date(2025, 2, 1)), _parsed("Public filing text. " * 30))
    store.add_filing(
        _ref("note-1", date(2025, 3, 1), form="NOTE"), _parsed("Harbor analyst note. " * 30, "Note"), tenant="harbor"
    )
    assert {c.accession for c in store.chunks(tickers=["AAA"], tenant="harbor")} == {"pub", "note-1"}
    assert {c.accession for c in store.chunks(tickers=["AAA"], tenant="northbrook")} == {"pub"}
    store.add_filing(_ref("pub", date(2025, 2, 1)), _parsed("Public filing text, reparsed. " * 30))
    assert len({c.accession for c in store.chunks(tickers=["AAA"], tenant="northbrook")}) == 1  # re-adding replaces


def test_documents_urls_and_concept_labels() -> None:
    store = CorpusStore()
    ref = _ref("a-2025", date(2025, 2, 1))
    parsed = _parsed("Net sales rose. " * 40)
    store.add_filing(ref, parsed)
    assert store.document_text("a-2025") == parsed.text
    found = store.filing_by_url(ref.url)
    assert found is not None and found.accession == "a-2025"
    facts = {
        "facts": {
            "us-gaap": {
                "Revenues": {"label": "Revenues", "description": "Amount of revenue.", "units": {"USD": []}},
                "NetIncomeLoss": {
                    "label": "Net Income (Loss) Attributable to Parent",
                    "description": "Profit.",
                    "units": {"USD": []},
                },
            }
        }
    }
    store.add_facts("0000000001", "AAA", facts)
    assert [c for c, _ in store.find_concepts("AAA", "net income")][:1] == ["NetIncomeLoss"]
    assert [c for c, _ in store.find_concepts("AAA", "Revenues")][:1] == ["Revenues"]


def test_read_only_connections_share_one_file(tmp_path: Path) -> None:
    path = tmp_path / "corpus.duckdb"
    writer = CorpusStore(path)
    writer.add_filing(_ref("a-2025", date(2025, 2, 1)), _parsed("Text. " * 40))
    writer.con.close()
    readers = [CorpusStore(path, read_only=True) for _ in range(2)]
    assert all(r.has_filing("a-2025") for r in readers)


def test_one_read_only_store_serves_parallel_tool_calls(tmp_path: Path) -> None:
    # the agent graph runs the tool calls of one turn in threads; four real runs failed with "connection is busy"
    path = tmp_path / "corpus.duckdb"
    writer = CorpusStore(path)
    for year in range(2015, 2025):
        writer.add_filing(_ref(f"a-{year}", date(year, 2, 1)), _parsed(f"Text of {year}. " * 400))
    writer.con.close()
    store = CorpusStore(path, read_only=True)

    def read(i: int) -> int:
        return len(store.filings("AAA")) + len(store.chunks(accessions=[f"a-{2015 + i % 10}"])[0].text[:1])

    with ThreadPoolExecutor(max_workers=16) as pool:
        assert set(pool.map(read, range(400))) == {11}


def test_a_failed_write_leaves_no_half_stored_filing(monkeypatch: pytest.MonkeyPatch) -> None:
    # review finding: the filings row was written before the chunks, so a crash left a filing the build skipped forever
    store = CorpusStore()

    def boom(*args: object, **kwargs: object) -> object:
        raise RuntimeError("interrupted")

    monkeypatch.setattr("pandas.DataFrame", boom)  # fails while the chunks are written
    with pytest.raises(RuntimeError):
        store.add_filing(_ref("a-2025", date(2025, 2, 1)), _parsed("Text. " * 400))
    monkeypatch.undo()
    assert not store.has_filing("a-2025") and store.document_text("a-2025") is None and store.chunks() == []
