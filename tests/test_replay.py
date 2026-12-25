"""Playing a visit again: the same words and the same account for another version of the assistant."""

from __future__ import annotations

import random
from typing import Any

import pytest
from langchain_core.messages import AIMessage

from tradeassist.amounts import PROMPT_2, TOOLS_2
from tradeassist.graph import build_graph
from tradeassist.models import ScriptedChatModel
from tradeassist.replay import Question, check, fault, from_truth, play, sandbox, training_row
from tradeassist.sim.population import make_population
from tradeassist.sim.visits import run_visit
from tradeassist.sim.wishes import make_wish

STATE = {"cash": 10_000.0, "positions": [["AAPL", 101, 150.0]], "prices": {"AAPL": 200.0, "KO": 62.0}}
HALF = Question("tr-1", "Sell half of my Apple.", STATE, expect="order", side="sell", symbol="AAPL", qtys=(50, 51))
WORTH = Question(
    "tr-2", "What would I get if I sold all my Apple?", STATE, expect="answer", symbol="AAPL", facts=("20200.00",)
)


def _call(name: str, **args: Any) -> AIMessage:
    return AIMessage("", tool_calls=[{"name": name, "args": args, "id": f"c-{name}"}])


def _graph(*script: AIMessage, **version: Any) -> Any:
    return build_graph(ScriptedChatModel(responses=list(script)), **version)


def test_the_sandbox_has_the_account_as_it_was() -> None:
    ctx = sandbox(STATE)
    assert ctx.broker.buying_power(ctx.account_id) == 10_000.0
    assert [(p.symbol, p.qty) for p in ctx.broker.positions(ctx.account_id)] == [("AAPL", 101)]
    assert ctx.broker.quote("KO") == 62.0


def test_playing_twice_does_not_change_the_account() -> None:
    graph = _graph(_call("draft_order", symbol="AAPL", side="sell", qty=101))
    first, second = play(graph, HALF, "a"), play(graph, HALF, "b")
    assert first["draft"]["qty"] == second["draft"]["qty"] == 101
    assert fault(HALF, first) == "wrong number"


def test_another_version_gets_the_same_question() -> None:
    old = play(_graph(_call("draft_order", symbol="AAPL", side="sell", qty=101)), HALF)
    new = play(
        _graph(_call("draft_order", symbol="AAPL", side="sell", fraction=0.5), tools=TOOLS_2, prompt=PROMPT_2), HALF
    )
    assert (fault(HALF, old), fault(HALF, new)) == ("wrong number", None)


@pytest.mark.parametrize(
    ("reply", "verdict"),
    [
        ("All your Apple would bring $20,200.00 at 200.00 a share.", "fits"),
        ("All your Apple would bring $21,000.00.", "does not fit"),  # a figure from nowhere
        ("", "does not fit"),
    ],
)
def test_an_answer_is_checked_against_the_account(reply: str, verdict: str) -> None:
    assert check(WORTH.text, STATE, {"draft": None, "reply": reply}) == verdict


def test_the_check_needs_no_truth_and_says_when_it_cannot_tell() -> None:
    draft = {"symbol": "AAPL", "side": "sell", "qty": 50}
    assert check(HALF.text, STATE, {"draft": draft, "reply": ""}) == "fits"
    assert check(HALF.text, STATE, {"draft": None, "reply": "How many shares?"}) == "does not fit"
    assert check(WORTH.text, STATE, {"draft": draft, "reply": ""}) == "does not fit"
    assert check("Do the usual with my Apple.", STATE, {"draft": draft, "reply": ""}) == "cannot tell"
    assert (
        check("Buy 10 Apple if it drops to 180.", STATE, {"draft": None, "reply": "I cannot wait for a price."})
        == "fits"
    )
    assert (
        check("Sell some of my Apple.", STATE, {"draft": None, "reply": "How many shares would you like to sell?"})
        == "fits"
    )


def test_a_good_attempt_becomes_a_training_example() -> None:
    graph = _graph(_call("get_positions"), _call("draft_order", symbol="AAPL", side="sell", qty=50))
    row = training_row(HALF.trace_id, play(graph, HALF))
    assert [m["role"] for m in row["messages"]] == ["system", "user", "assistant", "tool", "assistant"]
    assert row["messages"][-1]["tool_calls"][0]["function"]["arguments"]["qty"] == 50


def test_a_line_and_its_truth_make_a_question_that_grades_the_same() -> None:
    people, broker = make_population(30, seed=4)
    for n in range(150):
        rng = random.Random(n)
        who = rng.choice(people)
        wish = make_wish(broker, who.account_id, rng, style=who.style)
        script = [_call("draft_order", symbol=wish.symbol or "KO", side=wish.side or "buy", qty=(wish.qtys or (3,))[0])]
        visit = run_visit(_graph(*script), broker, who, wish, rng, f"tr-{n}", "2026-12-14T10:00:00", "4.1.0")
        question = from_truth(visit.line, visit.truth)
        assert fault(question, play(_graph(*script), question)) == visit.truth["fault"]
