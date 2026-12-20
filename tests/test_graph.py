"""The agent graph end to end with a scripted model: answer, draft, confirm, execute, reject."""

from typing import Any

import pytest
from langchain_core.messages import AIMessage

from tradeassist.broker import Broker, demo_broker
from tradeassist.graph import TradeGraph, build_graph
from tradeassist.models import ScriptedChatModel
from tradeassist.session import STEP_LIMIT_REPLY, confirm, send, thread_key
from tradeassist.tools import Context

CONV = "c1"


def _setup(*script: AIMessage) -> tuple[TradeGraph, Context, Broker]:
    broker = demo_broker()
    graph = build_graph(ScriptedChatModel(responses=list(script)))
    return graph, Context.open(broker, "northbrook", "u-alice", "ACCT-1001"), broker


def _call(name: str, **args: Any) -> AIMessage:
    return AIMessage("", tool_calls=[{"name": name, "args": args, "id": f"call-{name}-{len(args)}"}])


def _held(broker: Broker) -> dict[str, int]:
    return {p.symbol: p.qty for p in broker.positions("ACCT-1001")}


def test_answers_a_positions_question() -> None:
    graph, ctx, _ = _setup(_call("get_positions"), AIMessage("You hold 50 AAPL and 20 MSFT."))
    result = send(graph, ctx, CONV, "What do I hold?")
    assert result.reply == "You hold 50 AAPL and 20 MSFT."
    assert result.pending is None


def test_draft_confirm_fill() -> None:
    graph, ctx, broker = _setup(_call("draft_order", symbol="NVDA", side="buy", qty=10))
    result = send(graph, ctx, CONV, "Buy 10 shares of NVDA")
    assert result.reply is None
    assert result.pending is not None
    assert result.pending["draft_id"] == "D-0001"
    assert "NVDA" not in _held(broker)

    done = confirm(graph, ctx, CONV, approved=True)
    assert done.reply == "Order O-0001: bought 10 NVDA at 130.00."
    assert done.pending is None
    assert _held(broker)["NVDA"] == 10


def test_confirm_twice_fills_once() -> None:
    graph, ctx, broker = _setup(_call("draft_order", symbol="NVDA", side="buy", qty=10))
    send(graph, ctx, CONV, "Buy 10 shares of NVDA")
    confirm(graph, ctx, CONV, approved=True)
    again = confirm(graph, ctx, CONV, approved=True)
    assert again.reply == "Nothing to confirm."
    assert _held(broker)["NVDA"] == 10
    assert broker.buying_power("ACCT-1001") == 23_700


def test_reject_cancels() -> None:
    graph, ctx, broker = _setup(_call("draft_order", symbol="NVDA", side="buy", qty=10))
    send(graph, ctx, CONV, "Buy 10 shares of NVDA")
    done = confirm(graph, ctx, CONV, approved=False)
    assert done.reply == "Draft D-0001 cancelled. Nothing was sent."
    assert broker.get_draft("ACCT-1001", "D-0001").status == "cancelled"


def test_checks_block_a_confirmed_oversell() -> None:
    graph, ctx, broker = _setup(_call("draft_order", symbol="AAPL", side="sell", qty=60))
    send(graph, ctx, CONV, "Sell 60 shares of AAPL")
    done = confirm(graph, ctx, CONV, approved=True)
    assert done.reply == "Order not placed: insufficient shares."
    assert _held(broker)["AAPL"] == 50


def test_bad_draft_goes_back_to_model() -> None:
    graph, ctx, _ = _setup(_call("draft_order", symbol="NVDA", side="buy", qty=0), AIMessage("How many shares?"))
    result = send(graph, ctx, CONV, "Buy some NVDA")
    assert result.reply == "How many shares?"
    assert result.pending is None


def test_confirm_with_nothing_pending() -> None:
    graph, ctx, _ = _setup(AIMessage("unused"))
    assert confirm(graph, ctx, CONV, approved=True).reply == "Nothing to confirm."


def test_new_message_cancels_open_draft() -> None:
    graph, ctx, broker = _setup(
        _call("draft_order", symbol="NVDA", side="buy", qty=10), AIMessage("You hold 50 AAPL and 20 MSFT.")
    )
    send(graph, ctx, CONV, "Buy 10 shares of NVDA")
    result = send(graph, ctx, CONV, "Never mind. What do I hold?")
    assert result.reply == "You hold 50 AAPL and 20 MSFT."
    assert result.pending is None
    assert broker.get_draft("ACCT-1001", "D-0001").status == "cancelled"
    assert confirm(graph, ctx, CONV, approved=True).reply == "Nothing to confirm."


def test_conversations_are_private_to_their_user() -> None:
    graph, alice, broker = _setup(_call("draft_order", symbol="NVDA", side="buy", qty=10))
    send(graph, alice, CONV, "Buy 10 shares of NVDA")
    bob = Context.open(broker, "northbrook", "u-bob", "ACCT-1002")
    assert confirm(graph, bob, CONV, approved=True).reply == "Nothing to confirm."
    assert graph.get_state({"configurable": {"thread_id": thread_key(bob, CONV)}}).values == {}
    assert thread_key(alice, CONV) != thread_key(bob, CONV)
    assert broker.get_draft("ACCT-1001", "D-0001").status == "draft"


def test_an_advisor_keeps_clients_apart() -> None:
    graph, _, broker = _setup(_call("draft_order", symbol="SPY", side="sell", qty=10))
    for_dan = Context.open(broker, "harbor", "u-carol", "ACCT-2001")
    for_erin = Context.open(broker, "harbor", "u-carol", "ACCT-2002")
    assert send(graph, for_dan, CONV, "Sell 10 SPY").pending is not None
    assert confirm(graph, for_erin, CONV, approved=True).reply == "Nothing to confirm."
    assert confirm(graph, for_dan, CONV, approved=True).reply == "Order O-0001: sold 10 SPY at 600.00."


def test_two_drafts_in_one_turn_are_refused() -> None:
    two = AIMessage(
        "",
        tool_calls=[
            {"name": "draft_order", "args": {"symbol": "NVDA", "side": "buy", "qty": 10}, "id": "d-1"},
            {"name": "draft_order", "args": {"symbol": "MSFT", "side": "sell", "qty": 5}, "id": "d-2"},
        ],
    )
    graph, ctx, broker = _setup(two, AIMessage("Which order should I draft first?"), AIMessage("Sure."))
    result = send(graph, ctx, CONV, "Buy 10 NVDA and sell 5 MSFT")
    assert result.reply == "Which order should I draft first?"
    assert result.pending is None
    with pytest.raises(ValueError):
        broker.get_draft("ACCT-1001", "D-0001")  # nothing was drafted
    assert send(graph, ctx, CONV, "The NVDA one.").reply == "Sure."  # the conversation still works


def test_a_tool_loop_ends_with_a_reply() -> None:
    # A model stuck calling a tool: distinct messages, as a real model would send (each gets its own id).
    loop = [
        AIMessage("", tool_calls=[{"name": "get_quote", "args": {"symbol": "AAPL"}, "id": f"q-{i}"}]) for i in range(30)
    ]
    graph, ctx, _ = _setup(*loop)
    result = send(graph, ctx, CONV, "Quote AAPL")
    assert result.reply == STEP_LIMIT_REPLY
    assert result.pending is None
    state = graph.get_state({"configurable": {"thread_id": thread_key(ctx, CONV)}})
    assert state.next == ()
