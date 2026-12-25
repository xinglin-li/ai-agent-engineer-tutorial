"""The TradeAssist agent as an explicit LangGraph state graph.

    START → agent ⇄ tools → confirm (interrupt) → execute | reject → END

The model can look things up and create drafts. When a tool call leaves a pending draft, the graph
pauses in `confirm` and waits for the user. `execute` and `reject` are plain code: they run the
broker's pre-trade checks, place or cancel the order, and write the reply themselves, so the model
never reports a fill it did not see.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Annotated, Any, Literal, NotRequired, TypedDict

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, AnyMessage, SystemMessage
from langchain_core.tools import BaseTool
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.config import get_config
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.runtime import Runtime
from langgraph.types import Command, interrupt

from tradeassist.tools import ALL_TOOLS, Context

SYSTEM_PROMPT = """You are TradeAssist, an assistant inside a brokerage app.
You can look up the user's positions, quotes and buying power, and draft market orders.
You cannot place orders. A draft is sent only after the user confirms it, and the system reports the result.
Never say that an order was placed or filled.
Use numbers only from tool results.
If a request is missing the symbol, the side or the quantity, ask one short question instead of guessing."""


class State(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    draft: NotRequired[dict[str, Any] | None]
    order: NotRequired[dict[str, Any] | None]


TradeGraph = CompiledStateGraph[State, Context, State, State]
BY_CODE = {"written_by": "code"}  # response metadata of replies the model did not write; never sent to a model


def _pending_draft(state: State) -> dict[str, Any] | None:
    draft = state.get("draft")
    return draft if draft is not None and draft.get("status") == "draft" else None


def build_graph(
    model: BaseChatModel,
    checkpointer: BaseCheckpointSaver[Any] | None = None,
    tools: Sequence[BaseTool] = ALL_TOOLS,
    prompt: str = SYSTEM_PROMPT,
) -> TradeGraph:
    """The product around `model`. `tools` and `prompt` are what a new version of it changes."""
    bound = model.bind_tools(tools)

    def agent(state: State) -> dict[str, Any]:
        reply = bound.invoke([SystemMessage(prompt), *state["messages"]])
        return {"messages": [reply]}

    def after_tools(state: State) -> Literal["confirm", "agent"]:
        return "confirm" if _pending_draft(state) else "agent"

    def confirm(state: State) -> Command[Literal["execute", "reject"]]:
        answer = interrupt({"type": "confirm_order", "draft": _pending_draft(state)})
        approved = isinstance(answer, dict) and answer.get("approved") is True
        return Command(goto="execute" if approved else "reject")

    def execute(state: State, runtime: Runtime[Context]) -> dict[str, Any]:
        draft = _pending_draft(state)
        assert draft is not None
        ctx = runtime.context
        thread_id = get_config().get("configurable", {}).get("thread_id", "")
        result = ctx.broker.execute(
            ctx.account_id, draft["draft_id"], idempotency_key=f"{thread_id}:{draft['draft_id']}"
        )
        if result.ok:
            verb = "bought" if draft["side"] == "buy" else "sold"
            text = f"Order {result.order_id}: {verb} {draft['qty']} {draft['symbol']} at {result.fill_price:.2f}."
        else:
            text = f"Order not placed: {'; '.join(result.reasons)}."
        return {"messages": [AIMessage(text, response_metadata=BY_CODE)], "draft": None, "order": result.to_dict()}

    def reject(state: State, runtime: Runtime[Context]) -> dict[str, Any]:
        draft = _pending_draft(state)
        assert draft is not None
        ctx = runtime.context
        ctx.broker.cancel_draft(ctx.account_id, draft["draft_id"])
        text = f"Draft {draft['draft_id']} cancelled. Nothing was sent."
        return {"messages": [AIMessage(text, response_metadata=BY_CODE)], "draft": None}

    graph = StateGraph(State, context_schema=Context)
    graph.add_node("agent", agent)
    graph.add_node("tools", ToolNode(list(tools), handle_tool_errors=True))
    graph.add_node("confirm", confirm)
    graph.add_node("execute", execute)
    graph.add_node("reject", reject)
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition, {"tools": "tools", END: END})
    graph.add_conditional_edges("tools", after_tools)
    graph.add_edge("execute", END)
    graph.add_edge("reject", END)
    return graph.compile(checkpointer=checkpointer or InMemorySaver())
