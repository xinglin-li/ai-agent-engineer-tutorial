"""Prices that move from day to day."""

from __future__ import annotations

from tradeassist.broker import QUOTES, Account, Broker
from tradeassist.sim.market import prices_on


def test_the_same_day_has_the_same_prices_and_the_next_day_has_others() -> None:
    monday, tuesday = prices_on("2026-12-14"), prices_on("2026-12-15")
    assert monday == prices_on("2026-12-14")
    assert set(monday) == set(QUOTES)
    assert all(monday[s] != tuesday[s] for s in QUOTES)


def test_a_day_moves_a_price_by_a_few_percent_at_most() -> None:
    monday, tuesday, january = (prices_on(d) for d in ("2026-12-14", "2026-12-15", "2027-01-15"))
    assert all(abs(tuesday[s] / monday[s] - 1) < 0.08 for s in QUOTES)
    assert all(0.6 < january[s] / QUOTES[s] < 1.6 for s in QUOTES)


def test_prices_have_cents_and_hardly_ever_come_out_even() -> None:
    prices = [p for day in range(14, 19) for p in prices_on(f"2026-12-{day}").values()]
    assert all(round(p, 2) == p for p in prices)
    assert sum(p == int(p) for p in prices) <= 3


def test_nothing_moves_on_a_weekend() -> None:
    assert prices_on("2026-12-18") == prices_on("2026-12-19") == prices_on("2026-12-20")
    assert prices_on("2026-12-20") != prices_on("2026-12-21")


def test_the_broker_takes_the_prices_of_a_new_day() -> None:
    broker = Broker({"ACCT-1": Account("ACCT-1", "northbrook", ("u-1",), 100.0)}, dict(QUOTES))
    broker.set_quotes(prices_on("2026-12-14"))
    assert broker.quote("aapl") == prices_on("2026-12-14")["AAPL"]
