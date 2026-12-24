"""Where does each figure of an answer come from? A check in code, without a model.

A figure counts as traced when some tool returned the same digits, allowing for rounding and for the unit: filings print
"6,358" in a table headed "in millions", and the answer says "$6.358 billion". Years, one-digit counts, small whole numbers and the
digits inside links are not figures.

What it cannot see: a real figure used wrongly (the wrong year, the wrong line), and a figure that the model invented and then sent
through the calculator, because the calculator's result is a tool result too.
"""

from __future__ import annotations

import math
import re
from collections.abc import Iterable, Sequence

from tradeassist.research.grade import Number, extract_numbers

LINK = re.compile(r"https?://[^\s)>\]\"'*|]+")
UNITS = (1, 1e3, 1e6, 1e9, 1e-3, 1e-6, 1e-9, 100, 0.01)


def figures(text: str) -> list[Number]:
    """The numbers of an answer that are worth tracing."""
    out = []
    for n in extract_numbers(LINK.sub(" ", text).replace("**", "")):
        plain = n.unit == "" and not n.decimal and not n.scaled
        if n.digits >= 2 and not (plain and 1900 <= abs(n.value) <= 2100) and not (plain and abs(n.value) < 32):
            out.append(n)
    return out


def _rounded(x: float, digits: int) -> float:
    return 0.0 if x == 0 else round(x, digits - 1 - math.floor(math.log10(abs(x))))


def _known(texts: Iterable[str]) -> set[float]:
    return {abs(n.value) for text in texts for n in extract_numbers(text) if n.value}


def _traced(n: Number, known: set[float]) -> bool:
    want = _rounded(abs(n.value), n.digits)
    return any(math.isclose(_rounded(v * unit, n.digits), want, rel_tol=1e-9) for v in known for unit in UNITS)


def untraced(answer: str, tool_results: Sequence[str], question: str = "") -> list[Number]:
    """The figures of an answer that stand neither in a tool result nor in the question."""
    known = _known([*tool_results, question])
    return [n for n in figures(answer) if not _traced(n, known)]
