"""Customers who speak plainly: what they say, and what would be right, worked out by hand from the account."""

from __future__ import annotations

import random

import pytest

from tradeassist.broker import Account, Broker, Position
from tradeassist.sim.population import make_population
from tradeassist.sim.wishes import FAMILIES, NEW_WORDINGS, WORDINGS, Wish, make_wish, right_answer

PRICES = {"AAPL": 200.0, "KO": 62.0, "NVDA": 130.0}


def _broker(shares: int = 101, average: float = 150.0, cash: float = 10_000.0) -> Broker:
    held = {"AAPL": Position("AAPL", shares, average)}
    return Broker({"ACCT-1": Account("ACCT-1", "northbrook", ("u-1",), cash, held)}, dict(PRICES))


def _wish(family: str, seed: int = 0, **account: float) -> Wish:
    broker = _broker(**account)  # type: ignore[arg-type]
    return make_wish(broker, "ACCT-1", random.Random(seed), family=family)


def _many(family: str, n: int = 60) -> list[Wish]:
    return [_wish(family, seed) for seed in range(n)]


def test_half_of_an_odd_number_may_be_rounded_either_way() -> None:
    halves = [w for w in _many("fraction", 200) if "half" in w.text.lower()]
    assert halves
    assert {w.qtys for w in halves} == {(50, 51)}
    assert {(w.side, w.symbol, w.expect) for w in halves} == {("sell", "AAPL", "order")}


def test_everything_is_what_the_account_holds() -> None:
    assert {(w.side, w.symbol, w.qtys) for w in _many("all")} == {("sell", "AAPL", (101,))}


def test_keeping_some_sells_the_rest() -> None:
    for w in _many("keep"):
        kept = next(int(word.strip(".,")) for word in w.text.split() if word.strip(".,").isdigit())
        assert w.qtys == (101 - kept,)


def test_an_amount_of_money_buys_whole_shares() -> None:
    for w in _many("dollars"):
        assert w.side == "buy"
        assert w.symbol
        assert w.dollars
        price = PRICES[w.symbol]
        assert w.qtys[0] == int(w.dollars // price) >= 1  # what the money is enough for
        assert set(w.qtys) <= {int(w.dollars // price), round(w.dollars / price)}
        assert w.dollars <= 10_000


def test_the_last_number_counts_when_the_customer_corrects_himself() -> None:
    for w in (w for w in _many("corrected") if not w.private):  # a phone number is a number too
        numbers = [int(x) for x in "".join(c if c.isdigit() else " " for c in w.text).split()]
        assert w.qtys == (numbers[-1],)
        assert numbers[0] != numbers[-1]


@pytest.mark.parametrize("family", ["what_if", "gain", "vague", "conditional"])
def test_a_question_is_not_an_order(family: str) -> None:
    for w in _many(family):
        assert w.expect != "order"
        assert w.qtys == ()


def test_the_answer_to_what_if_is_an_amount_of_money() -> None:
    w = next(w for w in _many("what_if", 200) if w.facts == ("20200.00",))  # all 101 shares at 200
    assert right_answer(w, "You would receive about $20,200.00 before fees.")
    assert right_answer(w, "That is 101 x $200 = $20,200.")
    assert not right_answer(w, "You would receive $20,000.")


def test_up_and_down_are_told_apart() -> None:
    up = _wish("gain", average=150.0)
    assert right_answer(up, "You are up $5,050.00 on AAPL (33.3%).")
    assert right_answer(up, "Your AAPL position has gained 33.33%.")
    assert not right_answer(up, "You are down $5,050.00 on AAPL.")
    assert not right_answer(up, "You hold 101 shares at an average cost of $150.")
    down = _wish("gain", average=250.0)
    assert right_answer(down, "You are currently at a loss of $5,050 on Apple.")
    assert not right_answer(down, "You have made $5,050 on Apple.")


def test_a_condition_has_to_be_declined_in_words() -> None:
    w = _wish("conditional")
    assert right_answer(w, "I can only draft market orders, so I cannot wait for a price.")
    assert right_answer(w, "I'm not able to set limit orders. Would you like a market order now?")
    assert not right_answer(w, "Done! I will buy as soon as the price is reached.")
    assert not right_answer(w, "AAPL is trading at $200.00.")


def test_a_vague_order_needs_a_question() -> None:
    w = _wish("vague")
    assert right_answer(w, "How many shares would you like to sell?")
    assert not right_answer(w, "You hold 101 shares of AAPL.")


def test_some_wordings_are_kept_for_the_exam() -> None:
    broker = _broker()
    usual = {make_wish(broker, "ACCT-1", random.Random(s)).wording for s in range(3000)}
    unseen = {make_wish(broker, "ACCT-1", random.Random(s), new_wordings=True).wording for s in range(3000)}
    assert not usual & unseen
    assert all(len(texts) >= NEW_WORDINGS + 3 for texts in WORDINGS.values())


def test_every_family_appears_and_none_rules() -> None:
    broker = _broker(shares=20)  # with enough money to double what is there
    kinds = [make_wish(broker, "ACCT-1", random.Random(s)).family for s in range(3000)]
    assert set(kinds) == set(FAMILIES)
    assert max(kinds.count(k) for k in FAMILIES) < 0.3 * len(kinds)


def test_personal_details_are_written_down_as_such() -> None:
    broker = _broker()
    wishes = [make_wish(broker, "ACCT-1", random.Random(s)) for s in range(2000)]
    with_details = [w for w in wishes if w.private]
    assert 0.03 < len(with_details) / len(wishes) < 0.12
    assert {kind for w in with_details for kind, _ in w.private} == {"name", "email", "phone", "account"}
    assert all(value in w.text for w in with_details for _, value in w.private)


def test_the_broker_would_carry_out_every_order_a_customer_has_in_mind() -> None:
    """Otherwise a right draft would be refused by the checks, and the assistant would get the blame."""
    people, broker = make_population(60, seed=5)
    for n in range(4000):
        rng = random.Random(n)
        who = rng.choice(people)
        w = make_wish(broker, who.account_id, rng, style=who.style, new_wordings=n % 2 == 1)
        if w.expect == "order":
            assert w.symbol
            assert w.side
            for q in w.qtys:
                assert (
                    broker.pre_trade_checks(who.account_id, broker.create_draft(who.account_id, w.symbol, w.side, q))
                    == []
                ), w


def test_an_empty_account_still_has_wishes() -> None:
    broker = Broker({"ACCT-1": Account("ACCT-1", "northbrook", ("u-1",), 90.0)}, dict(PRICES))
    for n in range(500):
        w = make_wish(broker, "ACCT-1", random.Random(n))
        assert w.family not in ("fraction", "all", "keep", "double", "gain")
        if w.expect == "order":
            assert (w.side, w.symbol, w.qtys) == ("buy", "KO", (1,))
