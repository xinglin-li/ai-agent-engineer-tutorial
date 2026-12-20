"""Turn PDF filings into pages of text, with two parsers to compare.

- `pypdf`: fast, text only; keeps the PDF's own spacing, so table columns come out as runs of spaces.
- `pdfplumber`: about four times slower; lays characters out by position, which usually keeps table rows
  on one line.

Page numbers are 0-based, matching FinanceBench's `evidence_page_num`. Parsed pages are cached as one
JSONL file per document, so the slow step runs once.
"""

from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal

Parser = Literal["pypdf", "pdfplumber"]
PARSERS: tuple[Parser, ...] = ("pypdf", "pdfplumber")


@dataclass(frozen=True)
class Page:
    doc_name: str
    page: int  # 0-based
    text: str


def parse_pdf(path: Path, parser: Parser) -> list[Page]:
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    logging.getLogger("pdfminer").setLevel(logging.ERROR)
    doc = path.stem
    if parser == "pypdf":
        import pypdf

        return [Page(doc, i, page.extract_text() or "") for i, page in enumerate(pypdf.PdfReader(path).pages)]
    import pdfplumber

    with pdfplumber.open(path) as pdf:
        return [Page(doc, i, page.extract_text() or "") for i, page in enumerate(pdf.pages)]


def cache_path(processed: Path, parser: Parser, doc_name: str) -> Path:
    return processed / parser / f"{doc_name}.jsonl"


def save_pages(pages: list[Page], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(asdict(p)) + "\n" for p in pages), encoding="utf-8")


def load_pages(path: Path) -> list[Page]:
    return [Page(**json.loads(line)) for line in path.read_text(encoding="utf-8").splitlines() if line]


def load_parsed(processed: Path, parser: Parser, doc_names: list[str]) -> dict[str, list[Page]]:
    return {d: load_pages(cache_path(processed, parser, d)) for d in doc_names}
