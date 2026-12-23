"""One conversation: send a message, then confirm or reject a pending draft.

The checkpoint key of a conversation is built here from the session's identity, never taken from the
client: tenant, user, account, then the client's conversation id. Another user's key cannot be formed,
so their history and drafts are out of reach, and an advisor acting for two clients gets two separate
histories even with the same conversation id.

A new message while a draft is waiting cancels that draft first, so a draft can never be confirmed
against a conversation that has moved on. A turn that hits the step limit (a model stuck calling tools)
is closed with a fixed reply instead of an error, and the thread stays usable.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Protocol

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, ToolMessage
from langchain_core.runnables import RunnableConfig
from langgraph.errors import GraphRecursionError
from langgraph.types import Command

from tradeassist.graph import BY_CODE, TradeGraph
from tradeassist.tools import Context
from tradeassist.tracing import turn_span

RECURSION_LIMIT = 12  # graph steps per turn; a runaway tool loop stops here
STEP_LIMIT_REPLY = "Sorry, I could not finish that request. Please try again or rephrase it."


@dataclass
class TurnResult:
    reply: str | None
    pending: dict[str, Any] | None


class Owner(Protocol):
    """Whose conversation it is: a request's Context, or a simulated Persona."""

    @property
    def tenant_id(self) -> str: ...
    @property
    def user_id(self) -> str: ...
    @property
    def account_id(self) -> str: ...


def thread_key(ctx: Owner, conversation_id: str) -> str:
    return f"{ctx.tenant_id}:{ctx.user_id}:{ctx.account_id}:{conversation_id}"


def _config(ctx: Context, conversation_id: str) -> RunnableConfig:
    return {"configurable": {"thread_id": thread_key(ctx, conversation_id)}, "recursion_limit": RECURSION_LIMIT}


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


def _close_stuck_turn(graph: TradeGraph, config: RunnableConfig) -> None:
    """Answer any unanswered tool calls, then end the turn with a fixed reply."""
    messages = graph.get_state(config).values.get("messages", [])
    patch: list[AnyMessage] = []
    if messages and isinstance(messages[-1], AIMessage):
        patch += [ToolMessage("Stopped: step limit reached.", tool_call_id=c["id"]) for c in messages[-1].tool_calls]
    patch.append(AIMessage(STEP_LIMIT_REPLY, response_metadata=BY_CODE))
    graph.update_state(config, {"messages": patch}, as_node="agent")


def send(graph: TradeGraph, ctx: Context, conversation_id: str, text: str) -> TurnResult:
    config = _config(ctx, conversation_id)
    with turn_span(ctx, thread_key(ctx, conversation_id), {"message": text}) as record:
        if _pending(graph, config) is not None:
            graph.invoke(Command(resume={"approved": False}), config, context=ctx)
        try:
            graph.invoke({"messages": [HumanMessage(text)]}, config, context=ctx)
        except GraphRecursionError:
            _close_stuck_turn(graph, config)
        result = _result(graph, config)
        record(asdict(result))
    return result


def confirm(graph: TradeGraph, ctx: Context, conversation_id: str, approved: bool) -> TurnResult:
    config = _config(ctx, conversation_id)
    if _pending(graph, config) is None:
        return TurnResult("Nothing to confirm.", None)
    with turn_span(ctx, thread_key(ctx, conversation_id), {"approved": approved}) as record:
        graph.invoke(Command(resume={"approved": approved}), config, context=ctx)
        result = _result(graph, config)
        record(asdict(result))
    return result
