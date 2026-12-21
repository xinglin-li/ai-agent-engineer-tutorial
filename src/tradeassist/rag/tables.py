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
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal

_NUM = re.compile(r"(?<![\w.])(\()?(-)?\$?\s?(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?(\))?(?!\w)")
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
    """Numbers in reading order: `$5,363` is 5363, `(1,577)` and `-3` are negative, `12.5%` is 12.5."""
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


def evidence_rows(text: str) -> list[Row]:
    """Rows of label and values from text with one table cell per line; rows without values are dropped.

    Values on the label's own line count only when there are two or more after its last letter: a single
    number there is usually part of the label ("allowances of $95").
    """
    rows: list[Row] = []
    label, values = "", list[Decimal]()

    def close() -> None:
        if len(label) >= MIN_LABEL and values:
            rows.append(Row(label, tuple(values)))

    for line in text.splitlines():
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


def page_score(evidence_text: str, page_text: str) -> dict[str, int]:
    rows = evidence_rows(evidence_text)
    page = flatten_html_tables(page_text)
    found = set(numbers(page))
    values = [v for r in rows for v in r.values]
    return {
        "rows": len(rows),
        "rows_kept": sum(row_kept(r, page) for r in rows),
        "values": len(values),
        "values_kept": sum(v in found for v in values),
    }
