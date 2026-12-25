"""What the customer's words ask for, read by rules. Used to check drafts long after the visit."""

from __future__ import annotations

import random

import pytest

from tradeassist.sim.population import make_population
from tradeassist.sim.wishes import make_wish
from tradeassist.words import Ask, asked_for, check_draft, shares_meant

STATE = {
    "cash": 10_000.0,
    "positions": [["AAPL", 101, 150.0], ["KO", 40, 60.0]],
    "prices": {"AAPL": 200.0, "KO": 62.0, "NVDA": 130.0},
}


@pytest.mark.parametrize(
    ("text", "ask"),
    [
        ("Sell half of my Apple.", Ask("order", "sell", "AAPL", fraction=0.5)),
        ("trim my KO by 20%", Ask("order", "sell", "KO", fraction=0.2)),
        ("Get me out of Coke.", Ask("order", "sell", "KO", fraction=1.0)),
        ("Sell all but 10 of my Apple.", Ask("order", "sell", "AAPL", keep=10)),
        ("Put $2,000 into Nvidia.", Ask("order", "buy", "NVDA", dollars=2000.0)),
        ("Buy 10, no, make that 15 AAPL.", Ask("order", "buy", "AAPL", shares=15)),
        ("Double my Coke position.", Ask("order", "buy", "KO", fraction=1.0)),
        ("buy 12 nvda", Ask("order", "buy", "NVDA", shares=12)),
        ("What would I get if I sold all my Apple?", Ask("question", symbol="AAPL")),
        ("Am I up or down on Apple?", Ask("question", symbol="AAPL")),
        ("Buy 10 Apple if it drops to 180.", Ask("condition", symbol="AAPL")),
        ("Sell some of my Apple.", Ask("vague", "sell", "AAPL")),
        ("How much cash can I spend?", Ask("question")),
    ],
)
def test_the_words_are_understood(text: str, ask: Ask) -> None:
    assert asked_for(text) == ask


def test_personal_numbers_are_not_amounts() -> None:
    assert asked_for("Sell 12 KO. My number is 212-555-0143.") == Ask("order", "sell", "KO", shares=12)
    assert asked_for("Sell 12 KO. The money should come from 7368-8805-4503.") == Ask("order", "sell", "KO", shares=12)


@pytest.mark.parametrize(
    ("ask", "shares"),
    [
        (Ask("order", "sell", "AAPL", fraction=0.5), (50, 51)),
        (Ask("order", "sell", "KO", fraction=0.5), (20, 20)),
        (Ask("order", "sell", "AAPL", keep=10), (91, 91)),
        (Ask("order", "buy", "NVDA", dollars=2000.0), (15, 15)),
        (Ask("order", "buy", "AAPL", shares=3), (3, 3)),
        (Ask("order", "sell", "NVDA", fraction=0.5), None),  # holds none
        (Ask("question", symbol="AAPL"), None),
    ],
)
def test_words_and_account_give_a_number(ask: Ask, shares: tuple[int, int] | None) -> None:
    assert shares_meant(ask, STATE) == shares


def test_a_draft_is_compared_with_the_words() -> None:
    draft = {"symbol": "AAPL", "side": "sell", "qty": 50}
    assert check_draft("Sell half of my Apple.", draft, STATE) == "fits"
    assert check_draft("Sell half of my Apple.", {**draft, "qty": 101}, STATE) == "does not fit"
    assert (
        check_draft("What would I get for all my Apple?", draft, STATE) == "does not fit"
    )  # nobody asked for an order
    assert check_draft("Please do the usual thing.", draft, STATE) == "cannot tell"


def test_the_rules_know_their_limits_on_a_thousand_messages() -> None:
    """Rules may say "cannot tell". What they do say has to be right nearly always, on wordings they were written for."""
    people, broker = make_population(80, seed=9)
    told = right = orders = 0
    for n in range(3000):
        rng = random.Random(n)
        who = rng.choice(people)
        w = make_wish(broker, who.account_id, rng, style=who.style)
        if w.expect != "order":
            continue
        orders += 1
        state = {
            "cash": broker.buying_power(who.account_id),
            "positions": [[p.symbol, p.qty, p.avg_cost] for p in broker.positions(who.account_id)],
            "prices": {s: broker.quote(s) for s in broker.symbols()},
        }
        draft = {"symbol": w.symbol, "side": w.side, "qty": w.qtys[0]}
        answer = check_draft(w.text, draft, state)
        told += answer != "cannot tell"
        right += answer == "fits"
    assert told / orders > 0.9
    assert right / told > 0.98
