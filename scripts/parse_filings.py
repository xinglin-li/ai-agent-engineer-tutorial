"""Parse every downloaded filing with both parsers, in parallel, caching one JSONL per document and parser.

    python scripts/parse_filings.py --raw data/raw --out data/processed --workers 16 [--parsers pypdf]

Already-parsed documents are skipped. About 12,000 pages: pypdf takes minutes, pdfplumber longer.
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tradeassist.rag.parse import PARSERS, Parser, cache_path, parse_pdf, save_pages


def _one(pdf: str, parser: Parser, out: str) -> tuple[str, str, int, float]:
    start = time.time()
    pages = parse_pdf(Path(pdf), parser)
    save_pages(pages, cache_path(Path(out), parser, Path(pdf).stem))
    return Path(pdf).stem, parser, len(pages), time.time() - start


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--raw", default=os.environ.get("TRADEASSIST_DATA", "data/raw"))
    parser.add_argument("--out", default="data/processed")
    parser.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) // 2))
    parser.add_argument("--parsers", nargs="+", choices=PARSERS, default=list(PARSERS))
    args = parser.parse_args()
    pdfs = sorted((Path(args.raw) / "financebench" / "pdfs").glob("*.pdf"))
    jobs = [
        (str(p), name) for name in args.parsers for p in pdfs if not cache_path(Path(args.out), name, p.stem).exists()
    ]
    print(f"{len(jobs)} documents to parse with {args.workers} workers", flush=True)
    totals: dict[str, list[float]] = {name: [0.0, 0.0] for name in PARSERS}
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(_one, pdf, name, args.out) for pdf, name in jobs]
        for i, future in enumerate(as_completed(futures), 1):
            doc, name, pages, seconds = future.result()
            totals[name][0] += pages
            totals[name][1] += seconds
            print(f"{i}/{len(jobs)} {name:10} {doc} {pages} pages {seconds:.0f}s", flush=True)
    for name, (page_total, second_total) in totals.items():
        if page_total:
            print(f"{name}: {page_total:.0f} pages, {second_total / page_total:.2f} s per page of worker time")


if __name__ == "__main__":
    main()
