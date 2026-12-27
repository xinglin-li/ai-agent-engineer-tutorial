"""Questions built to tell one agent from several: how many separate lookups they need, and whether those can run at once.

"Wide" questions ask one figure for each of 1, 2, 4 or 8 companies; the lookups do not depend on each other, so a team can
split them. "Steps" questions stay with one company and need the result of the first step (the year revenue grew fastest)
before the second (the current ratio at that year's end), so splitting them buys nothing.

Truth is computed from XBRL as filed by the question date, like `xbrl_questions`. Some companies file two different figures
under two names of the same thing (total revenue, and revenue from contracts with customers). Then two answers are right, so
such a figure is not asked for. Every figure is graded on its own, next to the company it belongs to: an answer with the
right numbers beside the wrong names is wrong.
"""

from __future__ import annotations

import random
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import date

from tradeassist.research.datasets import ResearchTask
from tradeassist.research.grade import extract_numbers, numeric_match
from tradeassist.research.store import CorpusStore, Fact
from tradeassist.research.xbrl_questions import NET_INCOME, OTHER_TOTALS, REVENUE, _annual, _day, _growth, _instant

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
    also: Mapping[str, Sequence[str]] = field(default_factory=dict)  # part -> further figures that are right too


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


def _revenue_tags(store: CorpusStore, ticker: str, as_of: date) -> tuple[str, ...]:
    """Where to look for the total revenue. Card companies, banks and utilities file it under names of their own; what they
    earn from contracts with customers is only a part, and a figure worked out from that part would be wrong."""
    other = _annual(store, ticker, REVENUE, as_of)
    for name in OTHER_TOTALS:
        total = _annual(store, ticker, (name,), as_of)
        if total and (other is None or total[1][0].end >= other[1][0].end):
            return (name,)
    return REVENUE


def _readings(
    store: CorpusStore, ticker: str, tags: Sequence[str], end: date, as_of: date, *, reports_first: bool = True
) -> list[list[Fact]]:
    """The annual values under every tag that has one for the fiscal year ending on `end`, newest first."""
    series = (
        store.series(ticker, tag, annual=True, as_of=as_of, first_reported=False, limit=4, reports_first=reports_first)
        for tag in tags
    )
    return [values for values in series if any(f.end == end for f in values)]


def _agreed(values: Sequence[float | None]) -> float | None:
    """The one figure all readings give, to within the 1% the grader allows; None when they give different ones."""
    known = [v for v in values if v is not None]
    if not known or any(abs(v - known[0]) > 0.01 * abs(known[0]) for v in known):
        return None
    return known[0]


def _latest_year(
    store: CorpusStore, ticker: str, as_of: date, total: bool = True
) -> tuple[date, list[list[Fact]]] | None:
    """When the company's latest fiscal year ended, and its revenue (that year first) under every tag that has it."""
    tags = _revenue_tags(store, ticker, as_of) if total else REVENUE
    revenue = _annual(store, ticker, tags, as_of)
    if revenue is None:
        return None
    end = revenue[1][0].end
    return end, [revenue[1], *(r for r in _readings(store, ticker, tags, end, as_of) if r[0].end == end)]


def margins(
    store: CorpusStore, ticker: str, as_of: date, *, total: bool = True, reports_first: bool = True
) -> list[float]:
    """Every net margin that the filings allow for the latest fiscal year, in percent. Verizon files its profit with and
    without the share of the other owners of its subsidiaries: that makes two, and both are right."""
    latest = _latest_year(store, ticker, as_of, total)
    if latest is None:
        return []
    end, revenues = latest
    readings = _readings(store, ticker, NET_INCOME, end, as_of, reports_first=reports_first)
    profits = [next(f.value for f in r if f.end == end) for r in readings]
    return list(dict.fromkeys(p / r[0].value * 100 for p in profits for r in revenues if r[0].value))


def measures(
    store: CorpusStore, ticker: str, as_of: date, *, total: bool = True, reports_first: bool = True
) -> dict[str, float]:
    """The company's growth, net margin and current ratio for its latest fiscal year; a measure it lacks, or files in two
    versions, is left out. `total=False` takes the revenue of card companies and utilities from their contracts, which is
    only a part of it, and `reports_first=False` takes the profit from a proxy statement when that is the newest filing:
    notebook 23 drew its questions that way before we noticed (see `with_truth`)."""
    latest = _latest_year(store, ticker, as_of, total)
    if latest is None:
        return {}
    end, revenues = latest
    found = {
        "growth": _agreed([_growth(r) for r in revenues]),
        "margin": _agreed(margins(store, ticker, as_of, total=total, reports_first=reports_first)),
        "ratio": _current_ratio(store, ticker, end, as_of),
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
    tags = [*OTHER_TOTALS, *REVENUE, *NET_INCOME, "AssetsCurrent", "LiabilitiesCurrent"]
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


def with_truth(
    item: PartsTask, figures: Mapping[str, Mapping[str, float]], also: Mapping[str, Sequence[float]] | None = None
) -> PartsTask:
    """The same wide question with its truth taken from `figures`, the `measures` of every company as of its date. `also`
    has every figure that counts as right for a company with more than one (see `margins`)."""
    measure = item.task.task_id.split(":")[1]
    values = {ticker: figures[ticker][measure] for ticker in item.task.tickers}
    others = {ticker: [_figure(measure, v) for v in more] for ticker, more in (also or {}).items()}
    return replace(_wide(item.task.task_id, measure, values, item.task.as_of), also=others)


def generate_steps(store: CorpusStore, tickers: Sequence[str], as_of: date, n: int, seed: int = 0) -> list[PartsTask]:
    """Up to `n` questions about one company whose second step needs the answer to the first."""
    order = sorted(tickers)
    random.Random(f"{seed}:steps:{as_of.isoformat()}").shuffle(order)
    out: list[PartsTask] = []
    for ticker in order:
        tags = _revenue_tags(store, ticker, as_of)
        revenue = _annual(store, ticker, tags, as_of)
        if revenue is None:
            continue
        values = revenue[1]
        others = [r for r in _readings(store, ticker, tags, values[0].end, as_of) if r[0].end == values[0].end]
        growth = [_agreed([_growth(r[k : k + 2]) for r in (values, *others)]) for k in range(3)]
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


def _says(figure: str, text: str) -> bool:
    """Whether the text gives this figure. The questions ask for growth and margin "in percent", so 6.70 is as good as
    6.70%; an amount of money or a number of millions is not."""
    if numeric_match(f"**{figure}**", text) == 1.0:
        return True
    bare = [n for n in extract_numbers(text) if n.unit == "" and not n.scaled and n.decimal]
    percent = float(figure.rstrip("%"))
    return figure.endswith("%") and any(
        abs(abs(n.value) - abs(percent)) <= 0.01 * abs(percent) and not (n.signed == 1 and percent < 0)
        for n in bare
        if not (n.signed == -1 and percent > 0)
    )


def grade_parts(item: PartsTask, answer: str) -> PartsGrade:
    beside = _beside(list(item.truth), answer) if len(item.task.tickers) > 1 else dict.fromkeys(item.truth, answer)
    right = {p: any(_says(x, beside[p]) for x in (figure, *item.also.get(p, ()))) for p, figure in item.truth.items()}
    named = HIGHEST.findall(answer)
    return PartsGrade(right, None if item.best is None else bool(named) and named[-1] == item.best)
