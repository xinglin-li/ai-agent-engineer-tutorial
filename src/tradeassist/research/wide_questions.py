"""Questions built to tell one agent from several: how many separate lookups they need, and whether those can run at once.

"Wide" questions ask one figure for each of 1, 2, 4 or 8 companies; the lookups do not depend on each other, so a team can
split them. "Steps" questions stay with one company and need the result of the first step (the year revenue grew fastest)
before the second (the current ratio at that year's end), so splitting them buys nothing.

Truth is computed from XBRL as filed by the question date, like `xbrl_questions`. Every figure is graded on its own, next to
the company it belongs to: an answer with the right numbers beside the wrong names is wrong.
"""

from __future__ import annotations

import random
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date

from tradeassist.research.datasets import ResearchTask
from tradeassist.research.grade import numeric_match
from tradeassist.research.store import CorpusStore
from tradeassist.research.xbrl_questions import NET_INCOME, REVENUE, _annual, _day, _growth, _instant

ASK = {
    "growth": "revenue growth over the prior fiscal year, in percent,",
    "margin": "net profit margin (net income divided by total revenue), in percent,",
    "ratio": "current ratio at the fiscal year end (current assets divided by current liabilities)",
}
HIGHEST = re.compile(r"Highest:[\s*]*([A-Z][A-Z.\-]*)")


@dataclass(frozen=True)
class PartsTask:
    task: ResearchTask
    truth: dict[str, str]  # part -> its figure as an answer would write it; a part is a ticker, or "growth" and "ratio"
    best: str | None = None  # the company with the highest figure, when the question compares companies


@dataclass(frozen=True)
class PartsGrade:
    right: dict[str, bool]
    best_right: bool | None  # None when the question names no winner

    @property
    def all_right(self) -> bool:
        return all(self.right.values())

    @property
    def share(self) -> float:
        return sum(self.right.values()) / len(self.right)


def _figure(measure: str, value: float) -> str:
    return f"{value:.2f}" if measure == "ratio" else f"{value:.2f}%"


def _current_ratio(store: CorpusStore, ticker: str, end: date, as_of: date) -> float | None:
    assets = _instant(store, ticker, "AssetsCurrent", end, as_of)
    liabilities = _instant(store, ticker, "LiabilitiesCurrent", end, as_of)
    return assets.value / liabilities.value if assets and liabilities and liabilities.value else None


def measures(store: CorpusStore, ticker: str, as_of: date) -> dict[str, float]:
    """The company's growth, net margin and current ratio for its latest fiscal year; a measure it lacks is left out."""
    revenue = _annual(store, ticker, REVENUE, as_of)
    if revenue is None:
        return {}
    latest = revenue[1][0]
    income = _annual(store, ticker, NET_INCOME, as_of)
    same_year = next((f for f in income[1] if f.end == latest.end), None) if income else None
    found = {
        "growth": _growth(revenue[1]),
        "margin": same_year.value / latest.value * 100 if same_year and latest.value else None,
        "ratio": _current_ratio(store, ticker, latest.end, as_of),
    }
    return {k: v for k, v in found.items() if v is not None}


def _clear_order(values: Sequence[float]) -> bool:
    """No two companies share a figure, and the winner leads by more than rounding."""
    ranked = sorted(values, reverse=True)
    if len({round(v, 2) for v in values}) < len(values):
        return False
    return len(ranked) < 2 or ranked[0] - ranked[1] > 0.02 * max(abs(ranked[0]), 1.0)


def figures_only(store: CorpusStore) -> CorpusStore:
    """An in-memory copy with just the figures these questions use. Drawing hundreds of questions from the full table
    reads two million rows for every company and measure; from this copy it takes seconds."""
    tags = [*REVENUE, *NET_INCOME, "AssetsCurrent", "LiabilitiesCurrent"]
    rows = store.con.execute(f"SELECT * FROM facts WHERE concept IN ({', '.join('?' * len(tags))})", tags).df()
    small = CorpusStore()
    small.con.register("picked", rows)
    small.con.execute("INSERT INTO facts SELECT * FROM picked")
    small.con.unregister("picked")
    return small


def generate_wide(
    figures: Mapping[str, Mapping[str, float]], as_of: date, width: int, n: int, seed: int = 0
) -> list[PartsTask]:
    """Up to `n` questions that ask the same figure for `width` companies; the measures take turns.

    `figures` holds `measures` of every company as of the date."""
    known = {t: figures[t] for t in sorted(figures) if len(t) > 1}  # "T" or "F" would match plain words
    rng = random.Random(f"{seed}:{width}:{as_of.isoformat()}")
    out: list[PartsTask] = []
    for i in range(n):
        measure = list(ASK)[i % len(ASK)]
        pool = [t for t, m in known.items() if measure in m]
        for _ in range(200):
            if len(pool) < width:
                break
            picked = sorted(rng.sample(pool, width))
            values = {t: known[t][measure] for t in picked}
            task_id = f"wide-{width}:{measure}:{'-'.join(picked)}:{as_of.isoformat()}"
            if _clear_order(list(values.values())) and all(t.task.task_id != task_id for t in out):
                out.append(_wide(task_id, measure, values, as_of))
                break
    return out


def _wide(task_id: str, measure: str, values: dict[str, float], as_of: date) -> PartsTask:
    names = list(values)
    if len(names) == 1:
        question = (
            f"As of {_day(as_of)}, what was {names[0]}'s {ASK[measure]} for its most recent fiscal year? "
            "Give the figure to two decimals."
        )
    else:
        question = (
            f"As of {_day(as_of)}, what was the {ASK[measure]} of each of these companies for its most recent fiscal "
            f"year: {', '.join(names)}? Give every figure to two decimals. End with one line that says Highest: and the "
            "ticker of the company with the highest figure."
        )
    truth = {t: _figure(measure, v) for t, v in values.items()}
    expected = ", ".join(f"{t} **{v}**" for t, v in truth.items())
    task = ResearchTask(task_id, "xbrl", question, as_of, expected, f"wide-{len(names)}", tickers=tuple(names))
    return PartsTask(task, truth, max(values, key=lambda t: values[t]) if len(names) > 1 else None)


def generate_steps(store: CorpusStore, tickers: Sequence[str], as_of: date, n: int, seed: int = 0) -> list[PartsTask]:
    """Up to `n` questions about one company whose second step needs the answer to the first."""
    order = sorted(tickers)
    random.Random(f"{seed}:steps:{as_of.isoformat()}").shuffle(order)
    out: list[PartsTask] = []
    for ticker in order:
        revenue = _annual(store, ticker, REVENUE, as_of)
        values = revenue[1] if revenue else []
        growth = [_growth(values[k : k + 2]) for k in range(3)]
        rates = [g for g in growth if g is not None]
        if len(rates) < 3 or sorted(rates)[-1] - sorted(rates)[-2] < 1:
            continue  # a missing year, or no clear fastest one
        fastest = rates.index(max(rates))
        ratio = _current_ratio(store, ticker, values[fastest].end, as_of)
        if ratio is None:
            continue
        truth = {"growth": _figure("growth", rates[fastest]), "ratio": _figure("ratio", ratio)}
        question = (
            f"As of {_day(as_of)}, in which of its last three fiscal years did {ticker}'s revenue grow fastest over the "
            f"year before? Give that growth rate in percent and {ticker}'s current ratio (current assets divided by "
            "current liabilities) at the end of that fiscal year, both to two decimals."
        )
        expected = f"Growth **{truth['growth']}**, current ratio **{truth['ratio']}**"
        task_id = f"steps:{ticker}:{as_of.isoformat()}"
        task = ResearchTask(task_id, "xbrl", question, as_of, expected, "steps", tickers=(ticker,))
        out.append(PartsTask(task, truth))
        if len(out) == n:
            break
    return out


def _beside(names: Sequence[str], answer: str) -> dict[str, str]:
    """For each company, the text after its name up to the next company's."""
    spots = re.compile("|".join(rf"(?<![A-Za-z]){re.escape(n)}(?![A-Za-z])" for n in names))
    found = list(spots.finditer(answer))
    text = dict.fromkeys(names, "")
    for i, here in enumerate(found):
        end = found[i + 1].start() if i + 1 < len(found) else len(answer)
        text[here.group()] += answer[here.end() : end] + "\n"
    return text


def grade_parts(item: PartsTask, answer: str) -> PartsGrade:
    beside = _beside(list(item.truth), answer) if len(item.task.tickers) > 1 else dict.fromkeys(item.truth, answer)
    right = {part: numeric_match(f"**{figure}**", beside[part]) == 1.0 for part, figure in item.truth.items()}
    named = HIGHEST.findall(answer)
    return PartsGrade(right, None if item.best is None else bool(named) and named[-1] == item.best)
