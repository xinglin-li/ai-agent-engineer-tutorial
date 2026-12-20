"""Three ways to cut parsed pages into chunks.

- `chunk_pages`: one chunk per page. Simple; a table never splits, but long pages dilute the match.
- `chunk_fixed`: 1,500 characters with 200 of overlap, running across page breaks. The standard default;
  it cuts through the middle of tables and sentences.
- `chunk_paragraphs`: paragraphs (blank-line separated) merged up to about 1,200 characters, never across
  a page. Follows the document's own breaks, which filings do not always mark.

Every chunk carries its document, page span and tenant ("public" for filings everyone can read).
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass

from tradeassist.rag.parse import Page


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    doc_name: str
    tenant: str
    page_start: int
    page_end: int
    text: str


def chunk_pages(pages: list[Page], tenant: str = "public") -> list[Chunk]:
    return [
        Chunk(f"{p.doc_name}:p{p.page}", p.doc_name, tenant, p.page, p.page, p.text) for p in pages if p.text.strip()
    ]


def chunk_fixed(pages: list[Page], size: int = 1500, overlap: int = 200, tenant: str = "public") -> list[Chunk]:
    if not pages:
        return []
    text = ""
    page_at: list[int] = []  # the page of every character
    for p in pages:
        piece = p.text + "\n"
        text += piece
        page_at += [p.page] * len(piece)
    chunks: list[Chunk] = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        body = text[start:end]
        if body.strip():
            chunks.append(
                Chunk(
                    f"{pages[0].doc_name}:c{len(chunks)}",
                    pages[0].doc_name,
                    tenant,
                    page_at[start],
                    page_at[end - 1],
                    body,
                )
            )
        if end == len(text):
            break
        start = end - overlap
    return chunks


def chunk_paragraphs(pages: list[Page], target: int = 1200, tenant: str = "public") -> list[Chunk]:
    """A paragraph longer than `target` stays whole; a page with no blank lines is one paragraph."""
    chunks: list[Chunk] = []
    for p in pages:
        pieces: list[str] = []
        buffer = ""
        for para in (x.strip() for x in re.split(r"\n\s*\n", p.text)):
            if not para:
                continue
            if buffer and len(buffer) + len(para) + 2 > target:
                pieces.append(buffer)
                buffer = para
            else:
                buffer = f"{buffer}\n\n{para}" if buffer else para
        if buffer:
            pieces.append(buffer)
        chunks += [
            Chunk(f"{p.doc_name}:p{p.page}.{i}", p.doc_name, tenant, p.page, p.page, t) for i, t in enumerate(pieces)
        ]
    return chunks


CHUNKERS: dict[str, Callable[[list[Page]], list[Chunk]]] = {
    "page": chunk_pages,
    "fixed": chunk_fixed,
    "paragraph": chunk_paragraphs,
}
