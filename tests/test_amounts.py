"""Later versions of the order tools, and the check behind them."""

from __future__ import annotations

import difflib
import gzip
import json
from pathlib import Path
from typing import Any

import pytest
from langchain_core.messages import AIMessage, ToolMessage

from tradeassist.amounts import (
    FOUR_WAYS,
    PROMPT_2,
    PROMPT_3,
    PROMPT_FOUR_WAYS,
    TOOLS_2,
    TOOLS_3,
    checked,
    shares_for,
)
from tradeassist.broker import Account, Broker, Position
from tradeassist.graph import build_graph
from tradeassist.models import ScriptedChatModel
from tradeassist.session import send, thread_key
from tradeassist.tools import ALL_TOOLS, Context

DATA = Path(__file__).parents[1] / "days" / "data"


@pytest.mark.parametrize(
    ("side", "amount", "shares"),
    [
        ("sell", {"shares": 10}, 10),
        ("sell", {"fraction": 0.5}, 50),  # half of 101: rounded down, never more than was asked for
        ("sell", {"fraction": 1}, 101),
        ("sell", {"fraction": 1 / 3}, 33),
        ("sell", {"keep": 10}, 91),
        ("buy", {"dollars": 2_000}, 10),
        ("buy", {"dollars": 2_199}, 10),
        ("sell", {"dollars": 1_000}, 5),
        ("buy", {"fraction": 1}, 101),  # "double my position"
        ("sell", {"fraction": 0.001}, 1),  # a small part is still something
    ],
)
def test_code_does_the_arithmetic(side: Any, amount: dict[str, Any], shares: int) -> None:
    assert shares_for(side, held=101, price=200.0, **amount) == shares


@pytest.mark.parametrize(
    ("side", "amount", "message"),
    [
        ("sell", {}, "exactly one"),
        ("sell", {"shares": 5, "fraction": 0.5}, "exactly one"),
        ("sell", {"fraction": 50}, "between 0 and 1"),
        ("buy", {"keep": 10}, "only for a sale"),
        ("sell", {"keep": 200}, "holds 101"),
        ("buy", {"dollars": 100}, "one share costs"),
        ("sell", {"shares": 0}, "at least 1"),
    ],
)
def test_a_mistake_gets_an_answer_that_helps(side: Any, amount: dict[str, Any], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        shares_for(side, held=101, price=200.0, **amount)


def _run(script: list[Any], text: str) -> tuple[Any, list[ToolMessage]]:
    held = {"AAPL": Position("AAPL", 101, 150.0)}
    broker = Broker({"ACCT-1": Account("ACCT-1", "northbrook", ("u-1",), 10_000.0, held)}, {"AAPL": 200.0, "KO": 62.0})
    ctx = Context.open(broker, "northbrook", "u-1", "ACCT-1")
    graph = build_graph(ScriptedChatModel(responses=script), tools=FOUR_WAYS, prompt=PROMPT_FOUR_WAYS)
    result = send(graph, ctx, "chat", text)
    state = graph.get_state({"configurable": {"thread_id": thread_key(ctx, "chat")}}).values["messages"]
    return result, [m for m in state if isinstance(m, ToolMessage)]


def _call(name: str, **args: Any) -> AIMessage:
    return AIMessage("", tool_calls=[{"name": name, "args": args, "id": f"c-{name}"}])


def test_half_becomes_a_draft_of_fifty() -> None:
    result, tools = _run([_call("draft_order", symbol="AAPL", side="sell", fraction=0.5)], "Sell half of my Apple.")
    assert (result.pending["side"], result.pending["symbol"], result.pending["qty"]) == ("sell", "AAPL", 50)
    assert "101" in str(tools[0].text)  # the ticket says what it was half of


def test_an_estimate_creates_no_draft() -> None:
    script = [_call("estimate_order", symbol="AAPL", side="sell", fraction=1), AIMessage("You would receive $20,200.")]
    result, tools = _run(script, "What would I get for all my Apple?")
    assert result.pending is None
    assert json.loads(str(tools[0].text)) == {
        "symbol": "AAPL",
        "side": "sell",
        "shares": 101,
        "price": 200.0,
        "amount": 20_200.0,
    }


def test_positions_come_with_their_value_and_gain() -> None:
    _, tools = _run([_call("get_positions"), AIMessage("You are up $5,050.")], "Am I up on Apple?")
    assert json.loads(str(tools[0].text)) == [
        {
            "symbol": "AAPL",
            "qty": 101,
            "avg_cost": 150.0,
            "price": 200.0,
            "value": 20_200.0,
            "gain": 5_050.0,
            "gain_percent": 33.33,
        }
    ]


def test_a_refused_amount_reaches_the_model_as_text() -> None:
    result, tools = _run(
        [_call("draft_order", symbol="KO", side="sell", fraction=0.5), AIMessage("You hold no KO.")],
        "Sell half my Coke.",
    )
    assert result.pending is None
    assert "holds no KO" in str(tools[0].text)


def test_the_first_version_still_works_the_old_way() -> None:
    held = {"AAPL": Position("AAPL", 101, 150.0)}
    broker = Broker({"ACCT-1": Account("ACCT-1", "northbrook", ("u-1",), 10_000.0, held)}, {"AAPL": 200.0})
    ctx = Context.open(broker, "northbrook", "u-1", "ACCT-1")
    graph = build_graph(ScriptedChatModel(responses=[_call("draft_order", symbol="AAPL", side="sell", qty=7)]))
    pending = send(graph, ctx, "chat", "Sell 7 AAPL").pending
    assert pending
    assert pending["qty"] == 7


# ---- Version 3: a share of the whole account -------------------------------------------------------------------------


def _run_3(script: list[Any], text: str) -> tuple[Any, list[ToolMessage]]:
    held = {"AAPL": Position("AAPL", 101, 150.0)}
    broker = Broker({"ACCT-1": Account("ACCT-1", "northbrook", ("u-1",), 9_800.0, held)}, {"AAPL": 200.0, "KO": 62.0})
    ctx = Context.open(broker, "northbrook", "u-1", "ACCT-1")
    graph = build_graph(ScriptedChatModel(responses=script), tools=TOOLS_3, prompt=PROMPT_3)
    result = send(graph, ctx, "chat", text)
    state = graph.get_state({"configurable": {"thread_id": thread_key(ctx, "chat")}}).values["messages"]
    return result, [m for m in state if isinstance(m, ToolMessage)]


def test_a_tenth_of_the_account_is_worked_out_by_code() -> None:
    """The account is worth 101 x 200 + 9,800 = 30,000. A tenth is 3,000, or 15 shares, so 86 have to go."""
    script = [_call("rebalance", symbol="AAPL", percent=10), _call("draft_order", symbol="AAPL", side="sell", qty=86)]
    result, tools = _run_3(script, "Bring my Apple down to 10% of my portfolio.")
    assert json.loads(str(tools[0].text)) == {
        "symbol": "AAPL",
        "side": "sell",
        "shares": 86,
        "price": 200.0,
        "account_value": 30_000.0,
        "percent_now": 67.3,
    }
    assert (result.pending["side"], result.pending["qty"]) == ("sell", 86)


def test_a_share_of_something_not_yet_held_is_a_purchase() -> None:
    _, tools = _run_3(
        [_call("rebalance", symbol="KO", percent=5), AIMessage("Buy 24.")], "Make Coke 5% of my portfolio."
    )
    answer = json.loads(str(tools[0].text))
    assert (answer["side"], answer["shares"]) == ("buy", 24)  # 1,500 dollars at 62


@pytest.mark.parametrize(("percent", "message"), [(110, "between 0 and 100"), (67, "already")])
def test_a_goal_that_makes_no_sense_gets_an_answer_that_helps(percent: float, message: str) -> None:
    _, tools = _run_3([_call("rebalance", symbol="AAPL", percent=percent), AIMessage("Hm.")], "Rebalance Apple.")
    assert message in str(tools[0].text)


def test_sums_that_the_model_did_in_its_head_are_done_by_code() -> None:
    """Version 2 added "Total portfolio value" on its own and was wrong by 20 and by 100 dollars. And asked how far a stock is from
    break-even it subtracted two prices, and missed by 20 cents."""
    _, tools = _run_3([_call("get_positions"), AIMessage("$20,200.00 in all.")], "Show me my positions.")
    answer = json.loads(str(tools[0].text))
    assert answer["total_value"] == 20_200.0
    assert [(p["symbol"], p["gain_per_share"], p["gain"]) for p in answer["positions"]] == [("AAPL", 50.0, 5_050.0)]


def test_every_version_drafts_with_the_same_simple_form() -> None:
    """More ways to fill in the form were more ways to fill it in wrongly."""
    form = {t.name: t for t in ALL_TOOLS}["draft_order"]
    for tools in (TOOLS_2, TOOLS_3):
        assert next(t for t in tools if t.name == "draft_order") is form
    assert {t.name for t in TOOLS_3} - {t.name for t in TOOLS_2} == {"rebalance"}


# ---- The check between the model and the customer --------------------------------------------------------------------


def _checked(
    script: list[Any], *texts: str, tools: list[Any] | None = None, rules: int = 1
) -> tuple[Any, list[ToolMessage]]:
    held = {"AAPL": Position("AAPL", 83, 150.0)}
    broker = Broker({"ACCT-1": Account("ACCT-1", "northbrook", ("u-1",), 23_400.0, held)}, {"AAPL": 200.0, "KO": 62.0})
    ctx = Context.open(broker, "northbrook", "u-1", "ACCT-1")
    graph = build_graph(ScriptedChatModel(responses=script), tools=checked(tools or FOUR_WAYS, rules), prompt=PROMPT_2)
    for text in texts:
        result = send(graph, ctx, "chat", text)
    state = graph.get_state({"configurable": {"thread_id": thread_key(ctx, "chat")}}).values["messages"]
    return result, [m for m in state if isinstance(m, ToolMessage)]


def test_a_draft_that_says_something_else_goes_back_to_the_model() -> None:
    """ "Sell 1 Facebook" became an order for all 22 shares in experiment 25, and the customer confirmed it."""
    script = [
        _call("draft_order", symbol="AAPL", side="sell", fraction=1),
        _call("draft_order", symbol="AAPL", side="sell", shares=44),
    ]
    result, tools = _checked(script, "Dump 44 AAPL.")
    assert (result.pending["side"], result.pending["qty"]) == ("sell", 44)
    assert "sell 44 AAPL" in str(tools[0].text)
    assert "sell 83 AAPL" in str(tools[0].text)


def test_a_question_never_ends_in_a_draft() -> None:
    script = [_call("draft_order", symbol="AAPL", side="sell", fraction=1), AIMessage("You would receive $16,600.")]
    result, tools = _checked(script, "What would I get for all my Apple?")
    assert result.pending is None
    assert "question" in str(tools[0].text)


def test_what_the_rules_do_not_know_passes() -> None:
    result, _ = _checked(
        [_call("draft_order", symbol="AAPL", side="sell", shares=5)], "Please do the usual thing with my Apple."
    )
    assert result.pending["qty"] == 5


def test_the_last_message_counts() -> None:
    script = [AIMessage("Do you want me to draft it?"), _call("draft_order", symbol="AAPL", side="sell", shares=44)]
    result, _ = _checked(script, "What would I get for 44 Apple?", "Yes, go ahead.")
    assert result.pending["qty"] == 44


def test_a_check_is_only_as_good_as_its_rules() -> None:
    """The account is worth 83 x 200 + 23,400 = 40,000. A fifth is 8,000, or 40 shares, so 43 have to go. The rules of December read "20
    shares are to stay" out of the sentence, and refuse the right draft."""
    text, right = (
        "Bring my Apple down to 20% of my portfolio.",
        _call("draft_order", symbol="AAPL", side="sell", qty=43),
    )
    refused, tools = _checked([right, AIMessage("I could not draft that.")], text, tools=TOOLS_3, rules=2)
    assert refused.pending is None
    assert "sell 63 AAPL" in str(tools[0].text)  # 83 less 20: what these rules think the customer said
    assert "sell 43 AAPL" in str(tools[0].text)
    passed, _ = _checked([right], text, tools=TOOLS_3, rules=3)
    assert passed.pending["qty"] == 43


def test_the_model_sees_the_same_tools_with_and_without_the_check() -> None:
    for plain, with_check in zip(TOOLS_2 + FOUR_WAYS, checked(TOOLS_2 + FOUR_WAYS, 1), strict=True):
        assert (plain.name, plain.description, plain.args) == (with_check.name, with_check.description, with_check.args)


# ---- The instructions ------------------------------------------------------------------------------------------------


def test_a_person_changed_five_places_of_what_the_machine_had_written() -> None:
    machine = json.loads(gzip.decompress((DATA / "versions.json.gz").read_bytes()))["written"]["template"].splitlines()
    changes = [line for line in difflib.ndiff(machine, PROMPT_2.splitlines()) if line[0] in "+-"]
    assert [line[0] for line in changes].count("+") == 5
    assert "account_behind_the_tools" in "\n".join(machine)
    assert "account_behind_the_tools" not in PROMPT_2


def test_version_3_is_told_two_things_more() -> None:
    changes = [line for line in difflib.ndiff(PROMPT_2.splitlines(), PROMPT_3.splitlines()) if line[0] in "+-"]
    assert len(changes) == 4
    assert "rebalance" in "".join(changes)
    assert "buying power" in changes[-1]
