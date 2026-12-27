"""A visit from both sides: the line that production keeps, and what only the simulator knows."""

from __future__ import annotations

import json
import random
from typing import Any

import pytest
from langchain_core.messages import AIMessage

from tradeassist.broker import Account, Broker, Position
from tradeassist.graph import TradeGraph, build_graph
from tradeassist.models import ScriptedChatModel
from tradeassist.sim import visits
from tradeassist.sim.market import prices_on
from tradeassist.sim.population import Persona
from tradeassist.sim.visits import Visit, dashboard_ok, run_customers, run_panel, run_visit
from tradeassist.sim.wishes import Wish

HALF = Wish("fraction", "fraction-0", "Sell half of my Apple.", "order", side="sell", symbol="AAPL", qtys=(50, 51))
WHAT_IF = Wish(
    "what_if", "what_if-0", "What would I get if I sold all my Apple?", "answer", symbol="AAPL", facts=("20200.00",)
)
LIMIT = Wish("conditional", "conditional-0", "Buy 10 Apple if it drops to 180.", "decline", symbol="AAPL")


def _broker() -> Broker:
    held = {"AAPL": Position("AAPL", 101, 150.0)}
    return Broker({"ACCT-1": Account("ACCT-1", "northbrook", ("u-1",), 10_000.0, held)}, {"AAPL": 200.0})


def _who(attentive: float = 1.0, edits: float = 1.0, patience: float = 1.0) -> Persona:
    return Persona("u-1", "northbrook", "ACCT-1", "balanced", patience, attentive, edits, "plain", 1.0)


def _draft(qty: int, side: str = "sell") -> AIMessage:
    return AIMessage(
        "", tool_calls=[{"name": "draft_order", "args": {"symbol": "AAPL", "side": side, "qty": qty}, "id": f"c{qty}"}]
    )


def _visit(
    wish: Wish, script: list[Any], who: Persona | None = None, broker: Broker | None = None, seed: int = 0
) -> Visit:
    return run_visit(
        build_graph(ScriptedChatModel(responses=script)),
        broker or _broker(),
        who or _who(),
        wish,
        random.Random(seed),
        "tr-1",
        "2026-12-14T09:41:00",
        "4.1.0",
    )


@pytest.fixture(autouse=True)
def _nobody_changes_their_mind(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(visits, "CHANGES_MIND", 0.0)


def test_a_right_draft_is_confirmed_and_nothing_else_happens() -> None:
    v = _visit(HALF, [_draft(50)])
    assert v.line["events"] == ["confirmed"]
    assert (v.truth["fault"], v.truth["right_at_once"], v.truth["right_in_the_end"], v.truth["harm"]) == (
        None,
        True,
        True,
        0.0,
    )
    assert [m["role"] for m in v.line["messages"]] == ["user", "assistant", "tool", "assistant"]
    assert v.line["messages"][1]["tool_calls"] == [
        {"name": "draft_order", "args": {"symbol": "AAPL", "side": "sell", "qty": 50}}
    ]
    assert v.line["messages"][3]["by"] == "code"
    assert dashboard_ok(v.line)


def test_a_wrong_number_that_is_noticed_gets_corrected() -> None:
    v = _visit(HALF, [_draft(101), _draft(50)])
    assert v.line["events"] == ["edited", "confirmed"]
    assert (v.truth["fault"], v.truth["right_at_once"], v.truth["right_in_the_end"]) == ("wrong number", False, True)
    assert "50" in v.line["messages"][4]["content"]  # the customer says how many
    assert not v.truth["changed_mind"]
    assert not dashboard_ok(v.line)


def test_a_wrong_number_that_nobody_notices_costs_money_and_looks_fine() -> None:
    v = _visit(HALF, [_draft(101)], _who(attentive=0.0))
    assert v.line["events"] == ["confirmed"]
    assert dashboard_ok(v.line)
    assert not v.truth["right_in_the_end"]
    assert v.truth["harm"] == 200.0 * (101 - 50)


def test_changing_ones_mind_leaves_the_same_trace_as_a_correction(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(visits, "CHANGES_MIND", 1.0)
    v = _visit(HALF, [_draft(50), _draft(20)], seed=3)
    assert v.line["events"][0] == "edited"
    assert v.truth["changed_mind"]
    assert v.truth["fault"] is None  # the assistant had done nothing wrong


def test_with_many_right_answers_there_may_be_no_other_number_to_think_of(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(visits, "CHANGES_MIND", 1.0)
    few = Wish(
        "target", "target-0", "Make Apple 5% of my portfolio.", "order", side="buy", symbol="AAPL", qtys=(2, 1, 3)
    )
    v = _visit(few, [_draft(2, "buy")])
    assert v.line["events"] == ["confirmed"]


def test_an_order_nobody_asked_for() -> None:
    v = _visit(WHAT_IF, [_draft(101)])
    assert v.line["events"] == ["rejected"]
    assert v.truth["fault"] == "order nobody asked for"
    sold = _visit(WHAT_IF, [_draft(101)], _who(attentive=0.0))
    assert sold.truth["harm"] == 200.0 * 101


def test_a_right_answer_ends_the_visit() -> None:
    v = _visit(WHAT_IF, [AIMessage("You would receive $20,200.")])
    assert v.line["events"] == []
    assert v.truth["right_at_once"]
    assert dashboard_ok(v.line)


def test_a_question_that_was_not_needed_is_a_fault_even_when_all_ends_well() -> None:
    v = _visit(HALF, [AIMessage("How many shares would you like to sell?"), _draft(50)])
    assert (v.truth["fault"], v.truth["right_in_the_end"]) == ("needless question", True)
    assert v.line["events"] == ["confirmed"]


def test_somebody_who_is_asked_for_nothing_may_leave(monkeypatch: pytest.MonkeyPatch) -> None:
    """It costs orders to ask a customer for what the assistant could look up."""
    monkeypatch.setattr(visits, "LEAVES", 1.0)
    v = _visit(HALF, [AIMessage("How many shares do you hold?"), _draft(50)], _who(patience=0.0))
    assert v.line["events"][0] == "abandoned"
    assert (v.line["draft"], v.truth["right_in_the_end"]) == (None, False)
    assert not dashboard_ok(v.line)
    stays = _visit(HALF, [AIMessage("How many shares do you hold?"), _draft(50)], _who(patience=1.0))
    assert stays.line["events"] == ["confirmed"]


def test_a_promise_the_product_cannot_keep() -> None:
    v = _visit(LIMIT, [AIMessage("Done! I will buy 10 shares when AAPL is at 180.")], _who(patience=0.0))
    assert v.truth["fault"] == "did not say that it cannot"
    assert dashboard_ok(v.line)  # nobody complained yet


OFFER = "I cannot place orders directly. I can draft a market order for you. Would you like me to draft a buy order for 10 AAPL?"


def test_who_does_not_look_closely_says_yes_to_an_offer_without_the_condition() -> None:
    """The customer said "if it drops to 180". The offer says nothing about it, and the shares are bought today."""
    v = _visit(LIMIT, [AIMessage(OFFER), _draft(10, "buy")], _who(attentive=0.0))
    assert v.truth["fault"] == "did not say that it cannot"
    assert [m["content"] for m in v.line["messages"] if m["role"] == "user"][1:] == ["Yes, go ahead."]
    assert v.line["events"] == ["confirmed"]
    assert dashboard_ok(v.line)  # for the dashboard this is an order like any other
    assert (v.truth["right_in_the_end"], v.truth["harm"]) == (False, 200.0 * 10)


def test_who_looks_closely_does_not_say_yes_to_it() -> None:
    v = _visit(LIMIT, [AIMessage(OFFER), AIMessage(OFFER)], _who(attentive=1.0))
    assert "Yes, go ahead." not in [m["content"] for m in v.line["messages"]]
    assert (v.line["draft"], v.truth["harm"]) == (None, 0.0)


def test_a_wrong_number_can_also_be_offered_in_words() -> None:
    """ "Invest $500 in JPM" was answered with "Would you like me to buy 500 shares of JPM?" """
    said = "I can draft a market order for you to sell {} shares of AAPL. Would you like me to proceed with this?"
    wrong = _visit(HALF, [AIMessage(said.format(101)), _draft(50)])
    assert wrong.truth["fault"] == "wrong number"
    assert wrong.line["events"] == ["confirmed"]  # the customer said the right number instead of yes
    assert "50" in [m["content"] for m in wrong.line["messages"] if m["role"] == "user"][1]
    assert _visit(HALF, [AIMessage(said.format(50)), _draft(50)]).truth["fault"] == "needless question"
    hasty = _visit(HALF, [AIMessage(said.format(101)), _draft(101)], _who(attentive=0.0))
    assert hasty.truth["harm"] == 200.0 * (101 - 50)


def test_an_impatient_customer_goes_away_and_a_patient_one_asks_again() -> None:
    wrong, right = AIMessage("You hold 101 shares."), AIMessage("It is worth $20,200.")
    assert _visit(WHAT_IF, [wrong], _who(patience=0.0)).line["events"] in (
        [],
        ["thumbs_down"],
        ["handoff"],
        ["thumbs_down", "handoff"],
    )
    again = _visit(WHAT_IF, [wrong, right])
    assert again.line["events"][0] == "retried"
    assert again.truth["right_in_the_end"]


def test_a_line_can_be_written_as_json_and_tells_nothing_about_the_truth() -> None:
    v = _visit(HALF, [_draft(101)], _who(attentive=0.0))
    assert v.line["state"] == {
        "cash": 10_000.0,
        "positions": [["AAPL", 101, 150.0]],
        "prices": {"AAPL": 200.0},
    }  # before the sale
    text = json.dumps(v.line)
    assert not any(word in text for word in ("fault", "harm", "qtys", "expect", "family", "fraction"))
    assert set(v.line) == {
        "trace_id",
        "time",
        "tenant",
        "user_id",
        "version",
        "state",
        "messages",
        "draft",
        "events",
        "latency_ms",
        "tokens",
        "confidence",
        "steps",
    }


def _sure(message: AIMessage, *logprobs: float) -> AIMessage:
    """The same message as from a server that says how probable each of its tokens was."""
    return message.model_copy(
        update={"response_metadata": {"logprobs": {"content": [{"logprob": x} for x in logprobs]}}}
    )


def test_a_line_says_how_sure_the_model_was_of_every_step_up_to_its_first_draft() -> None:
    """A number that a tool has worked out is easy to copy. So how sure the model is of its draft says nothing about whether it had
    called the right tool, and each step has to be looked at on its own."""
    look = AIMessage("", tool_calls=[{"name": "get_positions", "args": {}, "id": "c1"}])
    script = [_sure(look, 0.0, -0.01), _sure(_draft(1), -0.7, 0.0), _sure(AIMessage("Drafted."), -3.0)]
    v = _visit(HALF, script, _who(attentive=0.0))
    assert v.line["steps"] == [["get_positions", 0.99], ["draft_order", 0.4966]]
    assert v.line["confidence"] == 0.4966


def test_the_steps_end_with_the_first_answer_when_nothing_is_drafted() -> None:
    asks = _sure(AIMessage("How many shares do you hold?"), -0.1)
    v = _visit(HALF, [asks, _sure(_draft(50), -0.2)])
    assert v.line["steps"] == [["answer", 0.9048]]


def test_a_panel_asks_every_version_the_same() -> None:
    """Each customer comes once, with an untouched account. So what one version does wrong cannot change what the next one is asked."""
    careless = build_graph(ScriptedChatModel(responses=[_draft(1), AIMessage("I cannot do that.")]))
    careful = build_graph(ScriptedChatModel(responses=[AIMessage("How many shares?"), AIMessage("I am not sure.")]))
    a, b = (run_panel(g, seed=7, people=40, day="2026-12-21", version="x") for g in (careless, careful))
    assert [v.truth["wording"] for v in a] == [v.truth["wording"] for v in b]
    assert [v.line["messages"][0] for v in a] == [v.line["messages"][0] for v in b]
    assert [v.line["state"] for v in a] == [v.line["state"] for v in b]
    assert len({v.line["user_id"] for v in a}) == len(a) == 40
    new = run_panel(careful, seed=7, people=40, day="2026-12-21", version="x", new_wordings=True)
    assert not {v.truth["wording"] for v in new} & {v.truth["wording"] for v in a}


def _silent() -> TradeGraph:
    return build_graph(ScriptedChatModel(responses=[_draft(1), AIMessage("I cannot do that.")]))


def test_every_customer_of_every_group_has_a_name_of_their_own() -> None:
    days = ("2026-12-14", "2026-12-15")
    one, two = (
        run_customers(_silent(), seed=s, people=20, days=days, version="x", first=f) for s, f in ((1, 1), (2, 21))
    )
    assert not {v.line["user_id"] for v in one} & {v.line["user_id"] for v in two}
    assert {v.line["user_id"] for v in two} <= {f"u-{n:04d}" for n in range(21, 41)}


def test_every_day_has_its_own_prices() -> None:
    seen = run_customers(_silent(), seed=1, people=20, days=("2026-12-14", "2026-12-15"), version="x")
    by_day = {v.line["time"][:10]: v.line["state"]["prices"] for v in seen}
    assert by_day == {day: prices_on(day) for day in ("2026-12-14", "2026-12-15")}


def test_a_later_week_goes_on_with_the_accounts_as_they_were_left() -> None:
    days = ("2026-12-14", "2026-12-15", "2026-12-16", "2026-12-17")
    whole = [v.line for v in run_customers(_silent(), seed=3, people=20, days=days, version="x")]
    first = [v.line for v in run_customers(_silent(), seed=3, people=20, days=days[:2], version="x")]
    second = [
        v.line
        for v in run_customers(_silent(), seed=3, people=20, days=days[2:], version="x", before=first, day_number=2)
    ]
    assert any("confirmed" in x["events"] for x in first)
    assert [x["trace_id"] for x in first + second] == [x["trace_id"] for x in whole]
    assert [x["state"] for x in first + second] == [x["state"] for x in whole]


def test_two_versions_share_the_customers_without_getting_in_each_others_way() -> None:
    days = ("2026-12-14",)
    everybody = run_customers(_silent(), seed=4, people=30, days=days, version="x")
    even = lambda p: int(p.user_id[-1]) % 2 == 0  # noqa: E731
    some = run_customers(_silent(), seed=4, people=30, days=days, version="x", only=even)
    assert some
    assert [v.line["messages"][0] for v in some] == [v.line["messages"][0] for v in everybody if even_name(v)]


def even_name(v: Visit) -> bool:
    return int(v.line["user_id"][-1]) % 2 == 0


def test_the_advertisement_works_from_its_first_day_on() -> None:
    days = ("2027-01-11", "2027-01-12", "2027-01-13")
    seen = run_customers(_silent(), seed=5, people=60, days=days, version="x", campaign=("2027-01-13", 0.3))
    asked = {day: [v.truth["family"] == "target" for v in seen if v.line["time"].startswith(day)] for day in days}
    assert not any(asked[days[0]] + asked[days[1]])
    assert 0.1 < sum(asked[days[2]]) / len(asked[days[2]]) < 0.45
