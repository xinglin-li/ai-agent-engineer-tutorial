"""Prices that move from day to day.

The demo prices are round numbers, and with round numbers a language model gets its divisions right too easily. "Put $2,000 into
Nvidia" is another question at 131.87 than at 130.
"""

from __future__ import annotations

import random
from datetime import date, timedelta
from functools import cache

from tradeassist.broker import QUOTES

FIRST_DAY = date(2026, 12, 11)  # the demo prices are those of this Friday
A_DAY = 0.015  # how much a price usually moves in one day


@cache
def _until(day: date) -> tuple[tuple[str, float], ...]:
    if day <= FIRST_DAY:
        return tuple(sorted(QUOTES.items()))
    before = _until(day - timedelta(days=1))
    if day.weekday() >= 5:
        return before
    rng = random.Random(f"prices-{day}")
    return tuple((s, p * (1 + max(-0.06, min(0.06, rng.gauss(0, A_DAY))))) for s, p in before)


def prices_on(day: str) -> dict[str, float]:
    """The price of every stock on a day such as "2026-12-14". The same day always has the same prices."""
    return {s: round(p, 2) for s, p in _until(date.fromisoformat(day))}
