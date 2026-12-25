"""A visit from both sides: the line that production keeps, and what only the simulator knows."""

from __future__ import annotations

import json
import random
from typing import Any

import pytest
from langchain_core.messages import AIMessage

from tradeassist.broker import Account, Broker, Position
from tradeassist.graph import build_graph
from tradeassist.models import ScriptedChatModel
from tradeassist.sim import visits
from tradeassist.sim.population import Persona
from tradeassist.sim.visits import Visit, dashboard_ok, run_panel, run_visit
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


def test_a_promise_the_product_cannot_keep() -> None:
    v = _visit(LIMIT, [AIMessage("Done! I will buy 10 shares when AAPL is at 180.")], _who(patience=0.0))
    assert v.truth["fault"] == "did not say that it cannot"
    assert dashboard_ok(v.line)  # nobody complained yet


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
    }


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
