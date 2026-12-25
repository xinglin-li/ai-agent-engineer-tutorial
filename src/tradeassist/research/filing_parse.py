"""EDGAR filing HTML to plain text with sections and markdown tables.

- Hidden blocks (`display:none`, the inline-XBRL header) are dropped; text inside visible `ix:*` tags is kept.
- Data tables become markdown, captioned with the last short line before them. Layout tables (one row, or
  at most two short cells per row) become plain lines, because filings often typeset headings that way.
- Sections are the "Item N." headings of 10-K and 10-Q filings. The table of contents names every Item
  too, so for each Item the heading followed by the longest stretch of text wins.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from html.parser import HTMLParser

BLOCK_TAGS = {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "section", "article", "hr"}
SKIP_TAGS = {"script", "style", "head", "title", "ix:header"}
VOID_TAGS = {"br", "hr", "img", "meta", "link", "input", "col", "wbr"}  # these have no end, however they are written
ITEM = re.compile(r"^\s*item\s+(\d{1,2}[a-d]?)\s*[.:\-—]?\s*(.*)$", re.IGNORECASE)
MIN_SECTION_CHARS = 300
ZERO_WIDTH = re.compile("[\u200b\u200c\u200d\ufeff]")
PART = re.compile(r"^\s*part\s+(iv|i{1,3})\b", re.IGNORECASE)
PAGE_FOOTER = re.compile(r"(\|\s*\d{1,3}\s*$)|(^\s*(page\s*)?\d{1,3}\s*$)|(form\s+10-[kq]\b)", re.IGNORECASE)


@dataclass(frozen=True)
class Section:
    item: str
    title: str
    start: int
    end: int


@dataclass(frozen=True)
class Table:
    start: int
    end: int
    markdown: str
    caption: str


@dataclass(frozen=True)
class ParsedFiling:
    text: str
    sections: list[Section]
    tables: list[Table]


def _clean(text: str) -> str:
    text = ZERO_WIDTH.sub("", text)  # filings pad empty cells with zero-width spaces
    return re.sub(r"[ \t\r\f\v\u00a0\u2009\u202f]+", " ", text).strip()


class _Collector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []  # finished lines and table placeholders
        self.line: list[str] = []
        self.skip_depth = 0
        self.stack: list[tuple[str, bool]] = []  # (tag, opened a hidden block)
        self.table_depth = 0
        self.rows: list[list[str]] = []
        self.row: list[str] | None = None
        self.cell: list[str] | None = None
        self.tables: list[list[list[str]]] = []

    def _flush_line(self) -> None:
        text = _clean("".join(self.line))
        if text:
            self.parts.append(text)
        self.line = []

    def _new_line(self) -> None:
        """A block begins or ends: outside a table that ends the line, inside a cell it keeps two words apart."""
        if not self.table_depth:
            self._flush_line()
        elif self.cell is not None:
            self.cell.append(" ")

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in VOID_TAGS:
            if tag in BLOCK_TAGS and not self.skip_depth:
                self._new_line()
            return
        style = (dict(attrs).get("style") or "").replace(" ", "").lower()
        hidden = tag in SKIP_TAGS or "display:none" in style
        self.stack.append((tag, hidden))
        if hidden:
            self.skip_depth += 1
            return
        if self.skip_depth:
            return
        if tag == "table":
            self.table_depth += 1
            if self.table_depth == 1:
                self._flush_line()
                self.rows = []
            return
        if self.table_depth == 1:  # a nested table's rows and cells become text in the outer cell
            if tag == "tr":
                self.row = []
            elif tag in ("td", "th"):
                self.cell = []
        if tag in BLOCK_TAGS:
            self._new_line()

    def handle_endtag(self, tag: str) -> None:
        if tag in VOID_TAGS:
            return
        while self.stack:
            open_tag, hidden = self.stack.pop()
            if hidden:
                self.skip_depth -= 1
            if open_tag == tag:
                break
        if self.skip_depth:
            return
        if self.table_depth:
            if tag == "table":
                self.table_depth -= 1
                if self.table_depth == 0:
                    self.tables.append(self.rows)
                    self.parts.append(f"\x00TABLE{len(self.tables) - 1}\x00")
            elif self.table_depth > 1:
                if tag in ("td", "th", "tr") and self.cell is not None:
                    self.cell.append(" ")
            elif tag in ("td", "th") and self.cell is not None and self.row is not None:
                self.row.append(_clean("".join(self.cell)))
                self.cell = None
            elif tag == "tr" and self.row is not None:
                if any(self.row):
                    self.rows.append(self.row)
                self.row = None
            elif tag in BLOCK_TAGS:
                self._new_line()
            return
        if tag in BLOCK_TAGS:
            self._new_line()

    def handle_data(self, data: str) -> None:
        if self.skip_depth:
            return
        if self.table_depth:
            if self.cell is not None:
                self.cell.append(data)
            return
        self.line.append(data)

    def close(self) -> None:
        super().close()
        self._flush_line()


def _merge_cells(row: list[str]) -> list[str]:
    """Filings split "$" and "1,234" into separate cells; join a lone currency or percent sign to its number."""
    out: list[str] = []
    for cell in row:
        joins_previous = bool(out) and ((out[-1] in ("$", "(") and bool(cell)) or cell in ("%", ")"))
        if joins_previous:
            out[-1] = out[-1] + cell
        else:
            out.append(cell)
    return out


def _is_layout(rows: list[list[str]]) -> bool:
    cells = [[c for c in r if c] for r in rows]
    if len(rows) <= 1:
        return True
    return all(len(r) <= 2 for r in cells) and sum(len(" ".join(r)) for r in cells) < 200


def _markdown(rows: list[list[str]]) -> str:
    rows = [[c for c in _merge_cells(r) if c] for r in rows]
    width = max(len(r) for r in rows)
    # A header row usually leaves the row-label column blank: pad it on the left, data rows on the right.
    rows = [([""] * (width - len(r)) + r) if i == 0 else (r + [""] * (width - len(r))) for i, r in enumerate(rows)]
    lines = ["| " + " | ".join(rows[0]) + " |", "|" + "---|" * width]
    lines += ["| " + " | ".join(r) + " |" for r in rows[1:]]
    return "\n".join(lines)


def parse_filing_html(html: str, form: str) -> ParsedFiling:
    collector = _Collector()
    collector.feed(html)
    collector.close()
    text_parts: list[str] = []
    tables: list[Table] = []
    pos = 0
    last_line = ""
    for part in collector.parts:
        if part.startswith("\x00TABLE"):
            rows = collector.tables[int(part[6:-1])]
            if not rows:
                continue
            if _is_layout(rows):
                block = " ".join(c for r in rows for c in _merge_cells(r) if c)
            else:
                block = _markdown(rows)
                caption = last_line if 0 < len(last_line) <= 200 else ""
                tables.append(Table(pos, pos + len(block), block, caption))
        else:
            block = part
            if not PAGE_FOOTER.search(part):  # "Apple Inc. | 2026 Form 10-K | 59" is a page footer, not a caption
                last_line = part
        text_parts.append(block)
        pos += len(block) + 1
    text = "\n".join(text_parts)
    return ParsedFiling(text, _sections(text, form), tables)


def _sections(text: str, form: str) -> list[Section]:
    if not form.upper().startswith(("10-K", "10-Q")):
        return []
    # A 10-Q repeats item numbers across its two parts (Part I Item 1 is the financial statements,
    # Part II Item 1 legal proceedings), so 10-Q items are keyed by part.
    by_part = form.upper().startswith("10-Q")
    candidates: list[tuple[int, str, str]] = []
    offset, part = 0, ""
    for line in text.split("\n"):
        part_match = PART.match(line)
        if part_match:
            part = part_match.group(1).upper()
        match = ITEM.match(line)
        if match and not line.lstrip().startswith("|"):
            item, title = match.group(1).upper(), line.strip()
            if by_part and part:
                item, title = f"{part}-{item}", f"Part {part}, {title}"
            candidates.append((offset, item, title))
        offset += len(line) + 1
    spans = [
        (start, item, title, (candidates[i + 1][0] if i + 1 < len(candidates) else len(text)) - start)
        for i, (start, item, title) in enumerate(candidates)
    ]
    # The body starts at the first Item's longest heading; table-of-contents lines come before it. After that
    # point each Item takes its longest heading (page headers repeat titles), or its last one if all are short
    # ("Item 16. Form 10-K Summary / None.").
    long_spans = [s for s in spans if s[3] >= MIN_SECTION_CHARS]
    if not long_spans:
        return []
    first = min(long_spans, key=lambda s: (_order(s[1]), -s[3]))
    first_item = first[1]
    body_start = max((s for s in long_spans if s[1] == first_item), key=lambda s: s[3])[0]
    best: dict[str, tuple[int, str, int]] = {}
    for start, item, title, length in spans:
        if start < body_start:
            continue
        current = best.get(item)
        is_long = length >= MIN_SECTION_CHARS
        if current is None or (is_long and length > current[2]) or (not is_long and current[2] < MIN_SECTION_CHARS):
            best[item] = (start, title, length)
    chosen = sorted((start, item, title) for item, (start, title, _) in best.items())
    sections = []
    for i, (start, item, title) in enumerate(chosen):
        end = chosen[i + 1][0] if i + 1 < len(chosen) else len(text)
        sections.append(Section(item, title, start, end))
    return sections


def _order(item: str) -> tuple[int, int, str]:
    """Document order of an Item key: "1" < "1A" < "2"; for 10-Q keys, Part I before Part II."""
    part, _, rest = item.rpartition("-")
    match = re.match(r"(\d+)([A-D]?)", rest)
    number, letter = (int(match.group(1)), match.group(2)) if match else (99, "")
    return ({"I": 1, "II": 2, "III": 3, "IV": 4}.get(part, 0), number, letter)
