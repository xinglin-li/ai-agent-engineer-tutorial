"""The corpus build stores what it can, counts what failed, and skips filings it already has."""

import importlib.util
import sys
from datetime import date
from pathlib import Path
from types import ModuleType

from tradeassist.research.edgar import FilingRef, HttpStatus
from tradeassist.research.store import CorpusStore

HTML = "<html><body><p>Item 7. Management's Discussion</p><p>" + "Revenue rose on demand. " * 40 + "</p></body></html>"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("build_research_corpus", Path("scripts/build_research_corpus.py"))
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["build_research_corpus"] = module
    spec.loader.exec_module(module)
    return module


class FakeClient:
    def __init__(self) -> None:
        self.gets: list[str] = []
        self.refs = {
            "AAA": [
                FilingRef(
                    "0000000001",
                    "AAA",
                    "10-K",
                    "a-1",
                    date(2024, 2, 1),
                    date(2023, 12, 31),
                    "a1.htm",
                    "https://x/a1.htm",
                ),
                FilingRef(
                    "0000000001",
                    "AAA",
                    "10-K",
                    "a-2",
                    date(2025, 2, 1),
                    date(2024, 12, 31),
                    "a2.htm",
                    "https://x/a2.htm",
                ),
            ],
            "OLD": [
                FilingRef(
                    "0000000099",
                    "OLD",
                    "10-K",
                    "o-1",
                    date(2022, 2, 1),
                    date(2021, 12, 31),
                    "o1.htm",
                    "https://x/o1.htm",
                )
            ],
        }

    def filings(
        self,
        ticker: str,
        forms: list[str] | None = None,
        start: date | None = None,
        end: date | None = None,
        cik: str | None = None,
    ) -> list[FilingRef]:
        return self.refs[ticker]

    def get(self, url: str) -> bytes:
        self.gets.append(url)
        if url.endswith("a2.htm"):
            raise HttpStatus(404)
        return HTML.encode()

    def cik_for(self, ticker: str) -> str:
        return {"AAA": "0000000001"}[ticker]

    def companyfacts(self, cik: str) -> dict[str, object]:
        if cik != "0000000001":
            raise HttpStatus(404)  # a delisted company without XBRL company facts
        return {
            "facts": {
                "us-gaap": {
                    "Revenues": {
                        "label": "Revenues",
                        "units": {
                            "USD": [
                                {
                                    "start": "2023-01-01",
                                    "end": "2023-12-31",
                                    "val": 5e8,
                                    "accn": "a-1",
                                    "fy": 2023,
                                    "fp": "FY",
                                    "form": "10-K",
                                    "filed": "2024-02-01",
                                }
                            ]
                        },
                    }
                }
            }
        }


def test_company_list_accepts_ciks_and_comments(tmp_path: Path) -> None:
    build = _load()
    path = tmp_path / "companies.txt"
    path.write_text("# core set\nAAA\nOLD 99   # delisted, by CIK\n\n", encoding="utf-8")
    assert build.read_companies(path) == [("AAA", None), ("OLD", "0000000099")]


def test_build_counts_stored_and_failed_and_resumes() -> None:
    build = _load()
    client, store = FakeClient(), CorpusStore()
    manifest = build.build(
        client, store, [("AAA", None), ("OLD", "0000000099")], ["10-K"], date(2019, 1, 1), date(2025, 12, 31)
    )
    assert (manifest["stored"], manifest["failed"], manifest["skipped"]) == (2, 1, 0)
    assert manifest["failures"][0]["accession"] == "a-2" and "404" in manifest["failures"][0]["error"]
    assert manifest["facts"] == 1 and manifest["facts_failed"] == ["OLD"]
    assert {c.accession for c in store.chunks()} == {"a-1", "o-1"}
    again = build.build(client, store, [("AAA", None)], ["10-K"], date(2019, 1, 1), date(2025, 12, 31))
    assert again["skipped"] == 1 and client.gets.count("https://x/a1.htm") == 1  # already stored: not downloaded again
