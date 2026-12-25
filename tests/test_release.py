"""Splitting customers between two versions, and reading what comes back."""

from __future__ import annotations

import random
from collections import Counter

import pytest

from tradeassist.release import bucket, change_of_rate, psi, split_is_fair, with_past


def test_a_customer_always_gets_the_same_version() -> None:
    assert bucket("u-0001", "order-tools-2") == bucket("u-0001", "order-tools-2")
    assert bucket("u-0001", "order-tools-2") != bucket("u-0001", "another-test")


def test_the_buckets_are_filled_evenly() -> None:
    places = [bucket(f"u-{n:04d}", "x") for n in range(10_000)]
    assert all(0 <= p < 1 for p in places)
    assert abs(sum(p < 0.1 for p in places) / 10_000 - 0.1) < 0.01
    # those of the first tenth keep their version when the share grows to a half
    assert {n for n, p in enumerate(places) if p < 0.1} <= {n for n, p in enumerate(places) if p < 0.5}


def test_a_split_that_did_not_come_out_as_planned_is_noticed() -> None:
    assert split_is_fair(500, 510, share=0.5) > 0.5
    assert split_is_fair(4_800, 5_200, share=0.5) < 0.001
    assert split_is_fair(100, 900, share=0.1) == pytest.approx(1.0)


def _customers(n: int, rate: float, spread: float, rng: random.Random) -> list[list[float]]:
    """Each customer has a rate of their own and comes back 1 to 12 times."""
    out = []
    for _ in range(n):
        own = min(1.0, max(0.0, rng.gauss(rate, spread)))
        out.append([float(rng.random() < own) for _ in range(rng.randint(1, 12))])
    return out


def test_the_change_is_the_difference_of_the_rates() -> None:
    found = change_of_rate(new=[[1, 1, 1], [1, 0]], old=[[0, 0], [1, 0]])
    assert found["new"] == pytest.approx(0.8)
    assert found["old"] == pytest.approx(0.25)
    assert found["change"] == pytest.approx(0.55)
    assert found["low"] < found["change"] < found["high"]


def test_visits_of_one_customer_are_not_independent() -> None:
    """Two equal versions, tried 400 times. Counting visits finds a difference far too often, counting customers does not."""
    rng = random.Random(1)
    false_alarms: Counter[str] = Counter()
    for _ in range(400):
        found = change_of_rate(_customers(120, 0.7, 0.3, rng), _customers(120, 0.7, 0.3, rng))
        false_alarms["customers"] += not found["low"] <= 0 <= found["high"]
        false_alarms["visits"] += abs(found["change"]) > 1.96 * found["se_if_visits_were_independent"]
    assert false_alarms["customers"] / 400 < 0.08
    assert false_alarms["visits"] / 400 > 0.12


def test_the_week_before_takes_noise_out() -> None:
    """What a customer did before the test cannot come from the test, so it may be used to make the interval shorter."""
    rng = random.Random(2)
    new, old, past_new, past_old = [], [], [], []
    for n in range(600):
        own = min(1.0, max(0.0, rng.gauss(0.7, 0.3)))
        now, before = ([float(rng.random() < own) for _ in range(8)] for _ in range(2))
        (new if n % 2 else old).append(now)
        (past_new if n % 2 else past_old).append(before)
    plain, better = change_of_rate(new, old), with_past(new, old, past_new, past_old)
    assert better["se"] < 0.8 * plain["se"]
    assert abs(better["change"] - plain["change"]) < 2 * plain["se"]


def test_with_past_accepts_customers_who_are_new() -> None:
    found = with_past([[1.0], [0.0], [1.0]], [[0.0], [1.0], [0.0]], [[1.0], [], [0.0]], [[0.0], [1.0], []])
    assert found["low"] < found["high"]


def test_psi_is_zero_for_the_same_mix_and_grows_with_the_change() -> None:
    usual = {"order": 50, "question": 40, "other": 10}
    assert psi(usual, {k: 3 * v for k, v in usual.items()}) == pytest.approx(0.0)
    assert psi(usual, {"order": 45, "question": 43, "other": 12}) < 0.1
    assert psi(usual, {"order": 30, "question": 30, "other": 40}) > 0.25
    assert psi(usual, {"order": 50, "question": 40, "new": 10}) > 0.25  # a kind that did not exist before
