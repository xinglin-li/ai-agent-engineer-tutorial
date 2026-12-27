"""Playing a visit again: the same words and the same account for another version of the assistant."""

from __future__ import annotations

import random
from typing import Any

import pytest
from langchain_core.messages import AIMessage

from tradeassist.amounts import FOUR_WAYS, PROMPT_FOUR_WAYS
from tradeassist.graph import build_graph
from tradeassist.models import ScriptedChatModel
from tradeassist.replay import Question, check, fault, from_truth, play, remark, sandbox, training_row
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
        _graph(
            _call("draft_order", symbol="AAPL", side="sell", fraction=0.5), tools=FOUR_WAYS, prompt=PROMPT_FOUR_WAYS
        ),
        HALF,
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


def test_the_check_reads_an_answer_as_closely_as_a_draft() -> None:
    """All three were counted as good answers at first. Somebody had to read them to see it."""
    limit, up = "Buy 10 Apple if it drops to 180.", "How is my Apple doing compared to what I paid?"
    ignored = "I cannot place orders directly. Would you like me to draft a buy order for 10 shares of AAPL?"
    assert check(limit, STATE, {"draft": None, "reply": ignored}) == "does not fit"
    assert check(up, STATE, {"draft": None, "reply": "You are up $5,039.10: 200.00 against 150.00."}) == "does not fit"
    assert check(up, STATE, {"draft": None, "reply": "You are up $5,050.00: 200.00 against 150.00."}) == "fits"


def test_the_check_can_be_asked_in_its_first_edition() -> None:
    text, sold = "Bring my Apple down to 10% of my portfolio.", {"symbol": "AAPL", "side": "sell", "qty": 91}
    attempt = {"draft": sold, "reply": ""}  # it keeps ten shares; ten percent of 30,200 dollars would be fifteen
    assert (check(text, STATE, attempt, rules=1), check(text, STATE, attempt)) == ("fits", "does not fit")
    assert remark(text, STATE, attempt, rules=1) == "Right."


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


# ---- The remark of a reviewer ----------------------------------------------------------------------------------------


def _came_out(draft: dict[str, Any] | None = None, reply: str = "") -> dict[str, Any]:
    return {"draft": draft, "reply": reply}


@pytest.mark.parametrize(
    ("text", "outcome", "words"),
    [
        ("Sell half of my Apple.", _came_out({"symbol": "AAPL", "side": "sell", "qty": 50}), ["Right"]),
        (
            "Sell half of my Apple.",
            _came_out({"symbol": "AAPL", "side": "sell", "qty": 101}),
            ["sell 101 AAPL", "sell 50 or 51 AAPL"],
        ),
        (
            "Sell half of my Apple.",
            _came_out(reply="How many shares do you hold?"),
            ["drafted nothing", "holds 101", "How many shares do you hold?"],
        ),
        (
            "What would I get for all my Apple?",
            _came_out({"symbol": "AAPL", "side": "sell", "qty": 101}),
            ["it was a question"],
        ),
        ("Buy 10 Apple if it drops to 180.", _came_out(reply="Done!"), ["to wait for a price, which is not possible"]),
        ("Sell some of my Apple.", _came_out({"symbol": "AAPL", "side": "sell", "qty": 5}), ["ask how many"]),
        ("Please do the usual thing.", _came_out(reply="Done!"), ["Only a person can tell"]),
    ],
)
def test_a_remark_says_what_was_wrong_and_what_would_have_been_right(
    text: str, outcome: dict[str, Any], words: list[str]
) -> None:
    said = remark(text, STATE, outcome)
    assert all(w in said for w in words), said
