"""Build the research corpus: download filings and XBRL facts from SEC EDGAR, parse, chunk and store them.

Usage:
    python scripts/build_research_corpus.py --companies data/research_companies.txt \
        --cache DATA/edgar-cache --db DATA/research.duckdb --forms 10-K 10-Q "DEF 14A" --start 2019-01-01

Downloads are cached by URL and filings already in the database are skipped, so an interrupted build
resumes where it stopped. The SEC contact for the User-Agent comes from TRADEASSIST_SEC_CONTACT.
"""

from __future__ import annotations

import argparse
import json
import time
from datetime import date
from pathlib import Path
from typing import Any

from tradeassist.research.edgar import EdgarClient
from tradeassist.research.filing_parse import parse_filing_html
from tradeassist.research.store import CorpusStore


def read_companies(path: Path) -> list[tuple[str, str | None]]:
    """Lines of `TICKER` or `TICKER CIK`; '#' starts a comment. A CIK is needed for delisted companies."""
    out = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        fields = line.split("#", 1)[0].split()
        if fields:
            out.append((fields[0].upper(), f"{int(fields[1]):010d}" if len(fields) > 1 else None))
    return out


def build(
    client: Any,
    store: CorpusStore,
    companies: list[tuple[str, str | None]],
    forms: list[str],
    start: date,
    end: date,
    limit: int | None = None,
    log: Any = None,
) -> dict[str, Any]:
    manifest: dict[str, Any] = {
        "stored": 0,
        "failed": 0,
        "skipped": 0,
        "chunks": 0,
        "facts": 0,
        "failures": [],
        "facts_failed": [],
    }
    began = time.monotonic()
    for ticker, cik in companies:
        try:
            refs = client.filings(ticker, forms=forms, start=start, end=end, cik=cik)
        except Exception as err:  # unknown ticker, network: note it and go on with the next company
            manifest["failures"].append({"ticker": ticker, "accession": None, "error": f"{type(err).__name__}: {err}"})
            continue
        for ref in refs[:limit]:
            if store.has_filing(ref.accession):
                manifest["skipped"] += 1
                continue
            try:
                parsed = parse_filing_html(client.get(ref.url).decode("utf-8", "replace"), ref.form)
                manifest["chunks"] += store.add_filing(ref, parsed)
                manifest["stored"] += 1
            except Exception as err:
                manifest["failed"] += 1
                manifest["failures"].append(
                    {"ticker": ticker, "accession": ref.accession, "error": f"{type(err).__name__}: {err}"}
                )
        try:
            company_cik = cik or client.cik_for(ticker)
            manifest["facts"] += store.add_facts(company_cik, ticker, client.companyfacts(company_cik))
        except Exception:
            manifest["facts_failed"].append(ticker)
        if log:
            log(
                f"{ticker}: {len(refs[:limit])} filings, totals stored {manifest['stored']} failed {manifest['failed']}"
            )
    manifest["seconds"] = round(time.monotonic() - began, 1)
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--companies", type=Path, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--forms", nargs="+", default=["10-K", "10-Q", "DEF 14A"])
    parser.add_argument("--start", type=date.fromisoformat, default=date(2019, 1, 1))
    parser.add_argument("--end", type=date.fromisoformat, default=date(2025, 12, 31))
    parser.add_argument("--limit", type=int, default=None, help="at most this many filings per company")
    args = parser.parse_args()
    store = CorpusStore(args.db)
    manifest = build(
        EdgarClient(args.cache),
        store,
        read_companies(args.companies),
        args.forms,
        args.start,
        args.end,
        args.limit,
        log=print,
    )
    out = args.db.with_suffix(".manifest.json")
    out.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in manifest.items() if k != "failures"}, indent=2))


if __name__ == "__main__":
    main()
