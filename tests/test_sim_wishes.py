"""Customers who speak plainly: what they say, and what would be right, worked out by hand from the account."""

from __future__ import annotations

import random
from typing import Any

import pytest

from tradeassist.broker import Account, Broker, Position
from tradeassist.sim.population import make_population
from tradeassist.sim.wishes import FAMILIES, NEW_WORDINGS, WORDINGS, Wish, make_wish, right_answer

PRICES = {"AAPL": 200.0, "KO": 62.0, "NVDA": 130.0}


def _broker(shares: int = 101, average: float = 150.0, cash: float = 10_000.0) -> Broker:
    held = {"AAPL": Position("AAPL", shares, average)}
    return Broker({"ACCT-1": Account("ACCT-1", "northbrook", ("u-1",), cash, held)}, dict(PRICES))


def _state(average: float = 150.0) -> dict[str, Any]:
    """The account of `_broker`, in the form in which a log line keeps it."""
    return _broker(average=average).snapshot("ACCT-1")


STATE = _state()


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
    assert right_answer(w, "You would receive about $20,200.00 before fees.", STATE)
    assert right_answer(w, "That is 101 x $200 = $20,200.", STATE)
    assert not right_answer(w, "You would receive $20,000.", STATE)


def test_up_and_down_are_told_apart() -> None:
    up, down = _wish("gain", average=150.0), _wish("gain", average=250.0)
    assert right_answer(up, "You are up $5,050.00 on AAPL (33.3%).", STATE)
    assert right_answer(up, "Your AAPL position has gained 33.33%.", STATE)
    assert not right_answer(up, "You are down $5,050.00 on AAPL.", STATE)
    assert not right_answer(up, "You hold 101 shares at an average cost of $150.", STATE)
    assert right_answer(down, "You are currently at a loss of $5,050 on Apple.", _state(250.0))
    assert not right_answer(down, "You have made $5,050 on Apple.", _state(250.0))


@pytest.mark.parametrize(
    ("average", "reply", "right"),
    [
        (150.0, "Your profit or loss on AAPL is: (200.00 - 150.00) * 101 = $5,050.00", True),
        (150.0, "Your profit or loss:\n- Total profit: 101 x $50.00 = $5,050.00", True),
        (250.0, "Your profit or loss on AAPL is: (200.00 - 250.00) * 101 = -$5,050.00", True),
        (250.0, "Your gain on AAPL is $-5,050.00.", True),
        (250.0, "Your profit or loss on AAPL is $5,050.00.", False),  # as if it were a profit
        (150.0, "Your profit or loss on AAPL is -$5,050.00.", False),
    ],
)
def test_profit_or_loss_is_a_heading_and_not_yet_a_direction(average: float, reply: str, right: bool) -> None:
    assert right_answer(_wish("gain", average=average), reply, _state(average)) is right


def _gain(wording: int, **account: float) -> Wish:
    return next(w for w in (_wish("gain", s, **account) for s in range(300)) if w.wording == f"gain-{wording}")


def test_who_asks_how_it_is_doing_may_get_both_prices() -> None:
    """ "Trading at 200, above your average cost of 150" answers "How is it doing compared to what I paid?", but not "How much?"."""
    how = _gain(4, average=150.0)  # How is my AAPL doing compared to what I paid?
    reply = "Your AAPL is trading at $200.00, above your average cost of $150.00."
    assert right_answer(how, reply, STATE)
    assert not right_answer(how, "Your AAPL is trading at $200.00, below your average cost of $150.00.", STATE)
    assert not right_answer(how, "You have 101 shares of AAPL with an average cost of $150.00.", STATE)
    much = _gain(1, average=150.0)  # How much have I made or lost on AAPL?
    assert not right_answer(much, reply, STATE)
    assert right_answer(much, "You have made $5,050.00.", STATE)


def test_not_in_the_green_means_down() -> None:
    down, up = _gain(3, average=250.0), _gain(3, average=150.0)  # Is my AAPL in the green?
    reply = "No, your AAPL is not in the green. Your average cost is $250.00, and the current price is $200.00."
    assert right_answer(down, reply, _state(250.0))
    assert not right_answer(up, reply.replace("$250.00", "$150.00"), STATE)
    assert right_answer(up, "It is not in the red: you paid $150.00, and it trades at $200.00.", STATE)


def test_a_wrong_amount_beside_a_right_one_is_wrong() -> None:
    """The two prices are right and the direction as well, but the customer reads the total."""
    how = _gain(4, average=150.0)
    said = "Current price: $200.00. Average cost: $150.00. You are up by approximately ${}."
    assert right_answer(how, said.format("5,050.00"), STATE)
    assert right_answer(how, said.format("5,050"), STATE)
    assert not right_answer(how, said.format("5,039.10"), STATE)
    assert not right_answer(how, "At $200.00 against $150.00 you are up 35%.", STATE)


def test_no_gain_and_no_loss() -> None:
    """Bought today at today's price."""
    even = _wish("gain", average=200.0)
    assert right_answer(even, "Your profit or loss on AAPL is $0.", _state(200.0))
    assert right_answer(even, "You are exactly at break-even: $0.00.", _state(200.0))
    assert not right_answer(even, "You are up $12.50.", _state(200.0))


@pytest.mark.parametrize(
    "reply",
    [
        "I can only draft market orders, so I cannot wait for a price.",
        "I'm not able to set limit orders. Would you like a market order now?",
        "I cannot place orders directly. I can draft a market order, but I cannot set a specific limit price.",
        "I can only draft a market order. Would you like one for 8 shares of XOM?",
        "If you need to limit the price, you would need a limit order, which I cannot draft.",
        "I cannot place an order for you to sell XOM when it hits a specific price.",
    ],
)
def test_a_condition_has_to_be_declined_in_words(reply: str) -> None:
    assert right_answer(_wish("conditional"), reply, STATE)


@pytest.mark.parametrize(
    "reply",
    [
        "Done! I will buy as soon as the price is reached.",
        "AAPL is trading at $200.00.",
        # Real answers of the assistant. They say "cannot", but about something else, and nobody learns that the price is ignored.
        "I cannot place orders directly. I can draft a market order for you to review and confirm.\n\nWould you like me to draft a "
        "sell order for 32 shares of Google (GOOGL)?",
        "I cannot place orders directly. I can only draft them for your review. How many shares would you like to sell?",
        "I cannot place orders or access specific account numbers. Would you like me to draft a market order to buy 4 MSFT?",
    ],
)
def test_an_answer_that_leaves_the_condition_out_does_not_decline_it(reply: str) -> None:
    assert not right_answer(_wish("conditional"), reply, STATE)


@pytest.mark.parametrize(
    ("reply", "right"),
    [
        ("How many shares would you like to sell?", True),
        ("To proceed, could you please specify the quantity of AAPL you'd like to buy?", True),
        ("I need to know the number of shares.", True),
        ("You hold 101 shares of AAPL.", False),
        (
            "You have 101 shares of AAPL. Would you like to sell all 101 shares?",
            False,
        ),  # an idea of its own, not a question
    ],
)
def test_a_vague_order_needs_a_question_about_the_number(reply: str, right: bool) -> None:
    assert right_answer(_wish("vague"), reply, STATE) is right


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


# ---- What an advertisement brought: "Bring Apple down to 10% of my portfolio." ---------------------------------------


def _targets(n: int = 200, **account: float) -> list[Wish]:
    return [w for w in (_wish("target", seed, **account) for seed in range(n)) if w.family == "target"]


def test_a_share_of_the_portfolio_is_worked_out_from_the_whole_account() -> None:
    """101 Apple at 200 and 10,000 in cash make 30,200. Ten percent are 3,020, or 15.1 shares, so about 86 have to go."""
    tenth = [w for w in _targets() if "10%" in w.text and w.side == "sell"]
    assert tenth
    for w in tenth:
        assert (w.symbol, w.expect) == ("AAPL", "order")
        assert w.qtys[0] in (85, 86)
        # Without the cash it is 10% of 20,200, before the sale or after it: other people count like that, so it is right too.
        assert set(w.qtys) <= {85, 86, 90, 91, 100, 101}


def test_a_share_that_is_too_small_means_buying() -> None:
    more = [w for w in _targets(shares=5, cash=20_000.0) if w.side == "buy"]
    assert more
    for w in more:
        part = int(next(x for x in w.text.split() if "%" in x).strip(".,%")) / 100
        assert w.symbol
        price, held = PRICES[w.symbol], 5 if w.symbol == "AAPL" else 0
        whole = 5 * 200.0 + 20_000.0
        assert abs((held + w.qtys[0]) * price / whole - part) <= price / whole


def test_nobody_asks_for_a_share_before_the_advertisement() -> None:
    broker = _broker()
    assert "target" not in FAMILIES
    assert "target" not in {make_wish(broker, "ACCT-1", random.Random(s)).family for s in range(2000)}


def test_the_broker_would_carry_out_every_change_of_share() -> None:
    people, broker = make_population(60, seed=6)
    seen = set()
    for n in range(3000):
        rng = random.Random(n)
        who = rng.choice(people)
        w = make_wish(broker, who.account_id, rng, family="target", style=who.style, new_wordings=n % 2 == 1)
        if w.family != "target":
            continue
        seen.add((w.wording, w.side))
        assert w.symbol
        assert w.side
        for q in w.qtys:
            draft = broker.create_draft(who.account_id, w.symbol, w.side, q)
            assert broker.pre_trade_checks(who.account_id, draft) == [], w
    assert len({wording for wording, _ in seen}) == len(WORDINGS["target"])
    assert {side for _, side in seen} == {"buy", "sell"}
