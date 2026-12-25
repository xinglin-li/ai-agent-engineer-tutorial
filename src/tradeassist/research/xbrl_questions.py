"""Research questions generated from XBRL facts, with answers computed in code.

Five families: a reported value (lookup), year-over-year growth (yoy), a margin from one period (margin),
a balance-sheet ratio at the fiscal year end (ratio), and which of two companies grew faster (compare).
Answers use what was filed by the question's as-of date, as the latest filing shows it: a growth rate uses
the prior-year comparative printed in the latest annual report, restated if it changed, because that is
the number an analyst reading the filing would use. Key results are bolded, as in the public reference
answers, so `grade.numeric_match` grades them.

Revenue is filed under different names across companies and years, and some companies file two figures for
one year: total revenue, and the part of it that comes from contracts with customers. The questions ask for
the total (`_revenue`), and never mix names across periods.

Until December 24, 2026 the generator took the first name it knew. That gave a wrong key to 4 of the 100
questions of this kind in the exam of the experiments. It came to light because every strong version "failed"
the same four with the same answers; day 11 of the tutorial tells how. The questions drawn are still the same
ones. The saved runs were marked with the old keys.
"""

from __future__ import annotations

import random
from collections.abc import Sequence
from datetime import date

from tradeassist.research.datasets import ResearchTask
from tradeassist.research.store import CorpusStore, Fact

REVENUE = (
    "RevenueFromContractWithCustomerExcludingAssessedTax",
    "Revenues",
    "SalesRevenueNet",
    "RevenueFromContractWithCustomerIncludingAssessedTax",
)
# the total under the name that its own industry uses: card companies and banks, and utilities
OTHER_TOTALS = ("RevenuesNetOfInterestExpense", "RegulatedAndUnregulatedOperatingRevenue")
NET_INCOME = ("NetIncomeLoss", "ProfitLoss")
FAMILIES = ("lookup", "yoy", "margin", "ratio", "compare")


def _money(value: float) -> str:
    if abs(value) >= 1e9:
        return f"${value / 1e9:,.2f} billion"
    return f"${value / 1e6:,.1f} million"


def _day(d: date) -> str:
    return f"{d:%B} {d.day}, {d.year}"


def _annual(store: CorpusStore, ticker: str, tags: Sequence[str], as_of: date) -> tuple[str, list[Fact]] | None:
    """The tag with the most recent annual value, and its annual values as the latest filing shows them."""
    best: tuple[str, list[Fact]] | None = None
    for tag in tags:
        values = store.series(ticker, tag, annual=True, as_of=as_of, first_reported=False, limit=4)
        if values and (best is None or values[0].end > best[1][0].end):
            best = (tag, values)
    return best


def _instant(store: CorpusStore, ticker: str, tag: str, end: date, as_of: date) -> Fact | None:
    return next(
        (
            f
            for f in store.series(ticker, tag, instant=True, as_of=as_of, first_reported=False, limit=12)
            if f.end == end
        ),
        None,
    )


def _growth(values: list[Fact]) -> float | None:
    """Growth of the latest period over the one before, only when that one ends about a year earlier."""
    if len(values) < 2 or values[1].value == 0:
        return None
    if not 345 <= (values[0].end - values[1].end).days <= 385:  # a missing year is not year-over-year
        return None
    return (values[0].value / values[1].value - 1) * 100


def _revenue(store: CorpusStore, ticker: str, as_of: date) -> tuple[str, list[Fact]] | None:
    """Total revenue under its name, newest year first. Of two figures for the same year the larger is the total. One with
    no year before it loses to one that has it: where that happened, it was a slip in the filing."""
    found = _annual(store, ticker, REVENUE, as_of)
    if found is None:
        return None
    end = found[1][0].end
    names = (*REVENUE, *OTHER_TOTALS)
    series = [(n, store.series(ticker, n, annual=True, as_of=as_of, first_reported=False, limit=4)) for n in names]
    same_year = [(name, values) for name, values in series if values and values[0].end == end]
    name, values = max(same_year, key=lambda x: (_growth(x[1]) is not None, x[1][0].value))
    if _growth(found[1]) is None:
        values = values[:1]  # the saved runs never asked for this growth; so the questions drawn stay the same ones
    return name, values


def _company(store: CorpusStore, ticker: str, as_of: date, families: Sequence[str]) -> list[ResearchTask]:
    revenue = _revenue(store, ticker, as_of)
    if revenue is None:
        return []
    tag, values = revenue
    latest = values[0]
    end = latest.end
    fy = f"the fiscal year ended {_day(end)}"
    source = f"(XBRL {tag}, filing {latest.accession})"

    def task(family: str, question: str, expected: str) -> ResearchTask:
        return ResearchTask(
            f"xbrl:{family}:{ticker}:{end.isoformat()}",
            "xbrl",
            question,
            as_of,
            expected,
            f"xbrl-{family}",
            tickers=(ticker,),
        )

    out = []
    if "lookup" in families:
        out.append(
            task(
                "lookup",
                f"What was {ticker}'s total revenue for {fy}?",
                f"{ticker} reported revenue of **{_money(latest.value)}** for {fy} {source}.",
            )
        )
    growth = _growth(values)
    if "yoy" in families and growth is not None:
        prior = values[1]
        out.append(
            task(
                "yoy",
                f"By what percentage did {ticker}'s revenue change in {fy}, compared with the prior fiscal year?",
                f"Revenue changed by **{growth:.2f}%**, from {_money(prior.value)} to {_money(latest.value)} {source}.",
            )
        )
    if "margin" in families:
        income = _annual(store, ticker, NET_INCOME, as_of)
        match = next((f for f in income[1] if f.end == end), None) if income else None
        if match is not None and latest.value:
            margin = match.value / latest.value * 100
            out.append(
                task(
                    "margin",
                    f"What was {ticker}'s net profit margin for {fy}?",
                    f"Net margin was **{margin:.2f}%**: net income {_money(match.value)} over revenue {_money(latest.value)}.",
                )
            )
    if "ratio" in families:
        assets = _instant(store, ticker, "AssetsCurrent", end, as_of)
        liabilities = _instant(store, ticker, "LiabilitiesCurrent", end, as_of)
        if assets and liabilities and liabilities.value:
            ratio = assets.value / liabilities.value
            out.append(
                task(
                    "ratio",
                    f"What was {ticker}'s current ratio at the end of {fy}?",
                    f"The current ratio was **{ratio:.2f}**: current assets {_money(assets.value)} over current liabilities {_money(liabilities.value)}.",
                )
            )
    return out


def generate(
    store: CorpusStore,
    tickers: Sequence[str],
    as_of: date,
    families: Sequence[str] = FAMILIES,
    seed: int = 0,
) -> list[ResearchTask]:
    tasks = [t for ticker in tickers for t in _company(store, ticker, as_of, families)]
    if "compare" in families:
        growth: dict[str, float] = {}
        for ticker in tickers:
            revenue = _revenue(store, ticker, as_of)
            g = _growth(revenue[1]) if revenue else None
            if g is not None:
                growth[ticker] = g
        names = sorted(growth)
        random.Random(seed).shuffle(names)
        for a, b in zip(names[::2], names[1::2], strict=False):
            if round(growth[a], 2) == round(growth[b], 2):
                continue
            winner = a if growth[a] > growth[b] else b
            tasks.append(
                ResearchTask(
                    task_id=f"xbrl:compare:{a}:{b}:{as_of.isoformat()}",
                    source="xbrl",
                    question=f"As of {_day(as_of)}, which company grew revenue faster in its most recent fiscal year: {a} or {b}?",
                    as_of=as_of,
                    expected=f"{winner} grew faster: {a} **{growth[a]:.2f}%**, {b} **{growth[b]:.2f}%**.",
                    qtype="xbrl-compare",
                    tickers=(a, b),
                )
            )
    return tasks


def split_by_company(
    tasks: Sequence[ResearchTask], test_share: float = 0.3, seed: int = 0
) -> tuple[list[ResearchTask], list[ResearchTask]]:
    """Train and test sets with no company in common; a comparison spanning both sides is dropped."""
    companies = sorted({c for t in tasks for c in t.tickers})
    random.Random(seed).shuffle(companies)
    test_cos = set(companies[: max(1, round(len(companies) * test_share))])
    train = [t for t in tasks if not set(t.tickers) & test_cos]
    test = [t for t in tasks if set(t.tickers) <= test_cos]
    return train, test
