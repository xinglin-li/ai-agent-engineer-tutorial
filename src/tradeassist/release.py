"""Two versions at work at the same time: who gets which one, and what the difference is.

A customer keeps the version, and counts once. Both sound like details. Without the first, one person sees two assistants. Without
the second, somebody who comes back ten times counts as ten witnesses, and the interval becomes too short: the visits of one
customer resemble each other.
"""

from __future__ import annotations

import hashlib
import math
from collections.abc import Mapping, Sequence

Visits = Sequence[Sequence[float]]  # for each customer the outcome of every visit, 0 or 1


def bucket(customer: str, test: str) -> float:
    """A place between 0 and 1 for a customer, always the same within one test. Below 0.1 is the first tenth."""
    digest = hashlib.sha256(f"{test}:{customer}".encode()).digest()
    return int.from_bytes(digest[:8], "big") / 2**64


def split_is_fair(new: int, old: int, share: float) -> float:
    """How often chance alone would give a split that is at least this far from the plan (a chi-square test).

    A tiny value means that something is wrong with the split or with the log, and that nothing else should be read yet."""
    n = new + old
    z = (new - n * share) / math.sqrt(n * share * (1 - share))
    return math.erfc(abs(z) / math.sqrt(2))


def _rate(group: Visits) -> tuple[float, float, float]:
    """(rate per visit, its variance with customers as witnesses, its variance if visits were independent)."""
    seen = [g for g in group if len(g)]
    visits, k = sum(map(len, seen)), len(seen)
    rate = sum(map(sum, seen)) / visits
    off = [sum(g) - rate * len(g) for g in seen]  # what each customer adds to the sum beyond what one would expect
    by_customer = k / max(1, k - 1) * sum(d * d for d in off) / visits**2
    return rate, by_customer, rate * (1 - rate) / visits


def _report(new: float, old: float, change: float, variance: float, naive: float) -> dict[str, float]:
    se = math.sqrt(variance)
    return {
        "new": new,
        "old": old,
        "change": change,
        "low": change - 1.96 * se,
        "high": change + 1.96 * se,
        "se": se,
        "se_if_visits_were_independent": math.sqrt(naive),
    }


def change_of_rate(new: Visits, old: Visits) -> dict[str, float]:
    """The difference of two rates with its 95% interval, counted by customer (the delta method for a ratio)."""
    (a, va, na), (b, vb, nb) = _rate(new), _rate(old)
    return _report(a, b, a - b, va + vb, na + nb)


def with_past(new: Visits, old: Visits, past_new: Visits, past_old: Visits) -> dict[str, float]:
    """The same difference after taking out what was known about each customer before the test began (CUPED).

    `past_new[i]` are the visits of customer `new[i]` in the weeks before, or empty for somebody new. The version cannot have had an
    influence on the past, so the correction does not move the difference on average. It only takes away noise."""
    plain = change_of_rate(new, old)
    (a, _, na), (b, _, nb) = _rate(new), _rate(old)
    before = [v for g in (*past_new, *past_old) for v in g]
    usual = sum(before) / len(before) if before else 0.0
    visits_new, visits_old = sum(map(len, new)), sum(map(len, old))

    def parts(group: Visits, past: Visits, rate: float) -> list[tuple[float, float]]:
        """For each customer: how far this week and the past are from what one would expect."""
        return [
            (sum(g) - rate * len(g), (sum(p) - usual * len(p)) / len(p) * len(g) if len(p) else 0.0)
            for g, p in zip(group, past, strict=True)
            if len(g)
        ]

    now, then = parts(new, past_new, a), parts(old, past_old, b)
    both = now + then
    spread = sum(x * x for _, x in both)
    theta = sum(y * x for y, x in both) / spread if spread else 0.0
    shift = theta * (sum(x for _, x in now) / visits_new - sum(x for _, x in then) / visits_old)

    def variance(rows: list[tuple[float, float]], visits: int) -> float:
        off = [y - theta * x for y, x in rows]
        middle = sum(off) / len(off)
        return len(off) / max(1, len(off) - 1) * sum((d - middle) ** 2 for d in off) / visits**2

    return _report(
        plain["new"],
        plain["old"],
        plain["change"] - shift,
        variance(now, visits_new) + variance(then, visits_old),
        na + nb,
    )


def psi(usual: Mapping[str, float], now: Mapping[str, float]) -> float:
    """How far the mix of kinds has moved from the usual one (population stability index).

    Below 0.1 hardly anything has changed, above 0.25 a lot has. A kind that is missing on one side counts as half a case."""
    kinds = sorted({*usual, *now})
    a, b = ([max(m.get(k, 0), 0.5) for k in kinds] for m in (usual, now))
    before, after = sum(a), sum(b)
    return sum((y / after - x / before) * math.log((y / after) / (x / before)) for x, y in zip(a, b, strict=True))
