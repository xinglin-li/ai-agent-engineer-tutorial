"""Version 2 of the order tools: the model repeats the amount as it was said, and code turns it into shares."""

from __future__ import annotations

import json
from typing import Any

import pytest
from langchain_core.messages import AIMessage, ToolMessage

from tradeassist.amounts import PROMPT_2, PROMPT_3, TOOLS_2, TOOLS_3, shares_for
from tradeassist.broker import Account, Broker, Position
from tradeassist.graph import build_graph
from tradeassist.models import ScriptedChatModel
from tradeassist.session import send, thread_key
from tradeassist.tools import Context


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
    graph = build_graph(ScriptedChatModel(responses=script), tools=TOOLS_2, prompt=PROMPT_2)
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
    """The account is worth 101 x 200 + 9,800 = 30,000. A tenth is 3,000, or 15 shares, so 86 are sold."""
    call = _call("draft_order", symbol="AAPL", side="sell", account_share=0.1)
    result, tools = _run_3([call], "Bring my Apple down to 10% of my portfolio.")
    assert (result.pending["side"], result.pending["qty"]) == ("sell", 86)
    assert "30,000.00" in str(tools[0].text)  # the ticket says what it was a tenth of


def test_a_share_of_something_not_yet_held_is_a_purchase() -> None:
    result, _ = _run_3(
        [_call("draft_order", symbol="KO", side="buy", account_share=0.05)], "Make Coke 5% of my portfolio."
    )
    assert (result.pending["side"], result.pending["qty"]) == ("buy", 24)  # 1,500 dollars at 62


def test_the_wrong_direction_is_explained() -> None:
    script = [_call("draft_order", symbol="AAPL", side="buy", account_share=0.1), AIMessage("Let me correct that.")]
    result, tools = _run_3(script, "I don't want more than 10% of my portfolio in Apple.")
    assert result.pending is None
    assert "67.3%" in str(tools[0].text)
    assert "sell" in str(tools[0].text)


def test_the_other_amounts_work_as_before() -> None:
    assert (
        _run_3([_call("draft_order", symbol="AAPL", side="sell", fraction=0.5)], "Sell half of my Apple.")[0].pending[
            "qty"
        ]
        == 50
    )
    names = {t.name: set(t.args) for t in TOOLS_3}
    before = {t.name: set(t.args) for t in TOOLS_2}
    assert names["draft_order"] - before["draft_order"] == {"account_share"}
    assert names["estimate_order"] - before["estimate_order"] == {"account_share"}
    assert set(names) == set(before)
