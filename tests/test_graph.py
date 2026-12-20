"""The agent graph end to end with a scripted model: answer, draft, confirm, execute, reject."""

from typing import Any

from langchain_core.messages import AIMessage

from tradeassist.broker import Broker, demo_broker
from tradeassist.graph import TradeGraph, build_graph
from tradeassist.models import ScriptedChatModel
from tradeassist.session import confirm, send
from tradeassist.tools import Context

THREAD = "t-1"


def _setup(*script: AIMessage) -> tuple[TradeGraph, Context, Broker]:
    broker = demo_broker()
    graph = build_graph(ScriptedChatModel(responses=list(script)))
    return graph, Context("ACCT-1001", broker), broker


def _call(name: str, **args: Any) -> AIMessage:
    return AIMessage("", tool_calls=[{"name": name, "args": args, "id": f"call-{name}-{len(args)}"}])


def _held(broker: Broker) -> dict[str, int]:
    return {p.symbol: p.qty for p in broker.positions("ACCT-1001")}


def test_answers_a_positions_question() -> None:
    graph, ctx, _ = _setup(_call("get_positions"), AIMessage("You hold 50 AAPL and 20 MSFT."))
    result = send(graph, THREAD, "What do I hold?", ctx)
    assert result.reply == "You hold 50 AAPL and 20 MSFT."
    assert result.pending is None


def test_draft_confirm_fill() -> None:
    graph, ctx, broker = _setup(_call("draft_order", symbol="NVDA", side="buy", qty=10))
    result = send(graph, THREAD, "Buy 10 shares of NVDA", ctx)
    assert result.reply is None
    assert result.pending is not None
    assert result.pending["draft_id"] == "D-0001"
    assert "NVDA" not in _held(broker)

    done = confirm(graph, THREAD, approved=True, ctx=ctx)
    assert done.reply == "Order O-0001: bought 10 NVDA at 130.00."
    assert done.pending is None
    assert _held(broker)["NVDA"] == 10


def test_confirm_twice_fills_once() -> None:
    graph, ctx, broker = _setup(_call("draft_order", symbol="NVDA", side="buy", qty=10))
    send(graph, THREAD, "Buy 10 shares of NVDA", ctx)
    confirm(graph, THREAD, approved=True, ctx=ctx)
    again = confirm(graph, THREAD, approved=True, ctx=ctx)
    assert again.reply == "Nothing to confirm."
    assert _held(broker)["NVDA"] == 10
    assert broker.buying_power("ACCT-1001") == 23_700


def test_reject_cancels() -> None:
    graph, ctx, broker = _setup(_call("draft_order", symbol="NVDA", side="buy", qty=10))
    send(graph, THREAD, "Buy 10 shares of NVDA", ctx)
    done = confirm(graph, THREAD, approved=False, ctx=ctx)
    assert done.reply == "Draft D-0001 cancelled. Nothing was sent."
    assert broker.get_draft("ACCT-1001", "D-0001").status == "cancelled"


def test_checks_block_a_confirmed_oversell() -> None:
    graph, ctx, broker = _setup(_call("draft_order", symbol="AAPL", side="sell", qty=60))
    send(graph, THREAD, "Sell 60 shares of AAPL", ctx)
    done = confirm(graph, THREAD, approved=True, ctx=ctx)
    assert done.reply == "Order not placed: insufficient shares."
    assert _held(broker)["AAPL"] == 50


def test_bad_draft_goes_back_to_model() -> None:
    graph, ctx, _ = _setup(_call("draft_order", symbol="NVDA", side="buy", qty=0), AIMessage("How many shares?"))
    result = send(graph, THREAD, "Buy some NVDA", ctx)
    assert result.reply == "How many shares?"
    assert result.pending is None


def test_confirm_with_nothing_pending() -> None:
    graph, ctx, _ = _setup(AIMessage("unused"))
    assert confirm(graph, THREAD, approved=True, ctx=ctx).reply == "Nothing to confirm."


def test_new_message_cancels_open_draft() -> None:
    graph, ctx, broker = _setup(
        _call("draft_order", symbol="NVDA", side="buy", qty=10), AIMessage("You hold 50 AAPL and 20 MSFT.")
    )
    send(graph, THREAD, "Buy 10 shares of NVDA", ctx)
    result = send(graph, THREAD, "Never mind. What do I hold?", ctx)
    assert result.reply == "You hold 50 AAPL and 20 MSFT."
    assert result.pending is None
    assert broker.get_draft("ACCT-1001", "D-0001").status == "cancelled"
    assert confirm(graph, THREAD, approved=True, ctx=ctx).reply == "Nothing to confirm."
