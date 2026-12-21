"""Did a parser keep a table's rows whole? A code check against FinanceBench's evidence text.

FinanceBench's evidence text puts every table cell on its own line:

    Net income including noncontrolling interest
    $
    5,363
    $
    4,869

`evidence_rows` rebuilds the rows: a line with letters starts a row (its letters are the label), and the
lines after it that have no letters hold the row's values. A row is **kept** when one line of the parsed page
holds the label and the row's values in the same order. Labels are compared on their letters only, so a
label whose spaces were lost ("Netincome") still matches. Markdown tables keep a row on one line; HTML
tables (`<tr>...</tr>`, which PaddleOCR-VL writes) are flattened to one line per row first.

Two numbers per page: **rows kept** (structure survived) and **values kept** (the numbers are somewhere on
the page, even if their rows fell apart).

Two things in the evidence text are not table content, and the score must not count them:

- **The page number.** FinanceBench's text starts or ends with the printed page number (`60`, `F-5`), which the
  row rebuilder would attach to a row as one more value. Document AI parsers drop page headers and footers on
  purpose, so the page number is removed before scoring (see `drop_page_number`).
- **A dash that is a separator, not a minus.** Docling joins two header levels as `December 31, - 2019`; only a dash
  directly in front of the digits (or of `$`) makes a number negative.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal

_NUM = re.compile(r"(?<![\w.])(\()?(-(?=\d|\$\s?\d))?\$?\s?(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?(\))?(?!\w)")
_PAGE_MARK = re.compile(r"\s*(?:[A-Z]{1,2}-)?\d{1,3}\s*")  # a printed page number: 60, F-5
_LETTER = re.compile(r"[A-Za-z]")
_TR = re.compile(r"<tr\b[^>]*>(.*?)</tr>", re.S | re.I)
_CELL = re.compile(r"<t[dh]\b[^>]*>(.*?)</t[dh]>", re.S | re.I)
_TAG = re.compile(r"<[^>]+>")
_TABLE_TAG = re.compile(r"</?(?:table|thead|tbody|tfoot|caption|colgroup|col)\b[^>]*>", re.I)
MIN_LABEL = 3  # letters


@dataclass(frozen=True)
class Row:
    label: str  # lowercase letters only
    values: tuple[Decimal, ...]


def numbers(text: str) -> list[Decimal]:
    """Numbers in reading order: `$5,363` is 5363, `(1,577)`, `-3` and `-$7` are negative, `12.5%` is 12.5.

    A dash followed by a space is a separator: `December 31, - 2019` gives 31 and 2019.
    """
    out = []
    for open_paren, minus, digits, frac, close_paren in _NUM.findall(text):
        value = Decimal(digits.replace(",", "") + frac)
        out.append(-value if minus or (open_paren and close_paren) else value)
    return out


def letters(text: str) -> str:
    return "".join(ch for ch in text.lower() if "a" <= ch <= "z")


def _trailing_numbers(line: str) -> list[Decimal]:
    last = max((m.end() for m in _LETTER.finditer(line)), default=0)
    return numbers(line[last:])


def drop_page_number(text: str, page: int | None = None) -> str:
    """Remove the printed page number (`60`, `F-5`) from a page's text.

    Without `page`, a bare number on the first or last non-empty line is the page number. With `page` (0-based index
    in the PDF), the first two and last two non-empty lines are checked, because a running header often comes first
    ("Table of Contents", then "62"); a bare number counts only if it is within 5 of `page + 1`, the usual offset
    between a PDF's index and its printed numbers. A number with a letter prefix (`F-5`) always counts.
    """
    lines = text.splitlines()
    filled = [i for i, line in enumerate(lines) if line.strip()]
    ends = filled[:1] + filled[-1:] if page is None else filled[:2] + filled[-2:]
    for i in set(ends):
        mark = _PAGE_MARK.fullmatch(lines[i])
        if not mark:
            continue
        digits = int("".join(ch for ch in lines[i] if ch.isdigit()))
        if page is None or not lines[i].strip().isdigit() or abs(digits - (page + 1)) <= 5:
            lines[i] = ""
    return "\n".join(lines)


def evidence_rows(text: str, page: int | None = None) -> list[Row]:
    """Rows of label and values from text with one table cell per line; rows without values are dropped.

    Values on the label's own line count only when there are two or more after its last letter: a single
    number there is usually part of the label ("allowances of $95"). The printed page number on the first or last
    lines is dropped first (see `drop_page_number`; pass `page` when it is known).
    """
    rows: list[Row] = []
    label, values = "", list[Decimal]()

    def close() -> None:
        if len(label) >= MIN_LABEL and values:
            rows.append(Row(label, tuple(values)))

    for line in drop_page_number(text, page).splitlines():
        if _LETTER.search(line):
            close()
            label = letters(line)
            trailing = _trailing_numbers(line)
            values = trailing if len(trailing) >= 2 else []
        else:
            values.extend(numbers(line))
    close()
    return rows


def flatten_html_tables(text: str) -> str:
    """Put each HTML table row on its own line, cells joined by ` | `, so rows compare like Markdown rows."""

    def row(match: re.Match[str]) -> str:
        cells = [" ".join(_TAG.sub(" ", cell).split()) for cell in _CELL.findall(match.group(1))]
        return "\n| " + " | ".join(cells) + " |"

    return _TABLE_TAG.sub("", _TR.sub(row, text))


def _in_order(needles: tuple[Decimal, ...], haystack: list[Decimal]) -> bool:
    it = iter(haystack)
    return all(any(value == x for x in it) for value in needles)


def row_kept(row: Row, page_text: str) -> bool:
    return any(row.label in letters(line) and _in_order(row.values, numbers(line)) for line in page_text.splitlines())


def page_score(evidence_text: str, page_text: str, page: int | None = None) -> dict[str, int]:
    rows = evidence_rows(evidence_text, page)
    parsed = flatten_html_tables(page_text)
    found = set(numbers(parsed))
    values = [v for r in rows for v in r.values]
    return {
        "rows": len(rows),
        "rows_kept": sum(row_kept(r, parsed) for r in rows),
        "values": len(values),
        "values_kept": sum(v in found for v in values),
    }
