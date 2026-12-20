"""One conversation thread: send a message, then confirm or reject a pending draft.

A new message while a draft is waiting cancels that draft first, so a draft can never be confirmed
against a conversation that has moved on.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from langgraph.types import Command

from tradeassist.graph import TradeGraph
from tradeassist.tools import Context

RECURSION_LIMIT = 12  # graph steps per turn; a runaway tool loop stops here


@dataclass
class TurnResult:
    reply: str | None
    pending: dict[str, Any] | None


def _config(thread_id: str) -> RunnableConfig:
    return {"configurable": {"thread_id": thread_id}, "recursion_limit": RECURSION_LIMIT}


def _pending(graph: TradeGraph, config: RunnableConfig) -> dict[str, Any] | None:
    for item in graph.get_state(config).interrupts:
        value = item.value
        if isinstance(value, dict) and value.get("type") == "confirm_order":
            draft: dict[str, Any] = value["draft"]
            return draft
    return None


def _result(graph: TradeGraph, config: RunnableConfig) -> TurnResult:
    pending = _pending(graph, config)
    if pending is not None:
        return TurnResult(None, pending)
    for message in reversed(graph.get_state(config).values.get("messages", [])):
        if isinstance(message, AIMessage) and not message.tool_calls:
            return TurnResult(str(message.text), None)
    return TurnResult(None, None)


def send(graph: TradeGraph, thread_id: str, text: str, ctx: Context) -> TurnResult:
    config = _config(thread_id)
    if _pending(graph, config) is not None:
        graph.invoke(Command(resume={"approved": False}), config, context=ctx)
    graph.invoke({"messages": [HumanMessage(text)]}, config, context=ctx)
    return _result(graph, config)


def confirm(graph: TradeGraph, thread_id: str, approved: bool, ctx: Context) -> TurnResult:
    config = _config(thread_id)
    if _pending(graph, config) is None:
        return TurnResult("Nothing to confirm.", None)
    graph.invoke(Command(resume={"approved": approved}), config, context=ctx)
    return _result(graph, config)
