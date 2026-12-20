"""In-process tools for the trading assistant.

Every tool reads the account from the runtime context. The serving code builds that context with
`Context.open` after checking that the signed-in user, inside their tenant, is granted on the account
picked in the app. No tool takes an account argument, so the model cannot act on another account
however it is prompted. The only write the model can make is a draft; placing an order
happens in code after the user confirms (see graph.py).
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass

from langchain.tools import ToolRuntime, tool
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.tools import BaseTool, ToolException
from langgraph.types import Command

from tradeassist.broker import Broker, Side


@dataclass(frozen=True)
class Context:
    """Who is asking and for which account. Set by the serving code per request, never by the model."""

    tenant_id: str
    user_id: str
    account_id: str
    broker: Broker

    @classmethod
    def open(cls, broker: Broker, tenant_id: str, user_id: str, account_id: str) -> Context:
        """Check the grant, then build the context. Raises PermissionError."""
        broker.authorize(tenant_id, user_id, account_id)
        return cls(tenant_id, user_id, account_id, broker)


@tool
def get_positions(runtime: ToolRuntime[Context]) -> str:
    """List the user's positions: symbol, quantity and average cost."""
    ctx = runtime.context
    return json.dumps([asdict(p) for p in ctx.broker.positions(ctx.account_id)])


@tool
def get_quote(symbol: str, runtime: ToolRuntime[Context]) -> str:
    """Get the latest price of a stock by ticker symbol, for example AAPL."""
    try:
        price = runtime.context.broker.quote(symbol)
    except ValueError as err:
        raise ToolException(str(err)) from err
    return json.dumps({"symbol": symbol.upper(), "price": price})


@tool
def get_buying_power(runtime: ToolRuntime[Context]) -> str:
    """Get the cash the user can spend on new buys, in USD."""
    ctx = runtime.context
    return json.dumps({"buying_power": ctx.broker.buying_power(ctx.account_id)})


ONE_DRAFT_AT_A_TIME = "only one order can be drafted at a time; ask the user which order to draft first"


def _drafts_requested(runtime: ToolRuntime[Context]) -> int:
    """How many draft_order calls the model's latest message makes."""
    for message in reversed(runtime.state.get("messages", [])):
        if isinstance(message, AIMessage):
            return sum(call["name"] == "draft_order" for call in message.tool_calls)
    return 0


@tool
def draft_order(symbol: str, side: Side, qty: int, runtime: ToolRuntime[Context]) -> Command[None]:
    """Draft one market order for the user to review. It is not sent until the user confirms."""
    if _drafts_requested(runtime) > 1:
        raise ToolException(ONE_DRAFT_AT_A_TIME)  # the user confirms one draft at a time
    ctx = runtime.context
    try:
        draft = ctx.broker.create_draft(ctx.account_id, symbol, side, qty)
    except ValueError as err:
        raise ToolException(str(err)) from err
    content = json.dumps(draft.to_dict()) + "\nAwaiting the user's confirmation."
    message = ToolMessage(content, tool_call_id=runtime.tool_call_id or "")
    return Command(update={"draft": draft.to_dict(), "messages": [message]})


@tool
def cancel_draft(draft_id: str, runtime: ToolRuntime[Context]) -> str:
    """Cancel a draft order that has not been sent."""
    ctx = runtime.context
    try:
        draft = ctx.broker.cancel_draft(ctx.account_id, draft_id)
    except ValueError as err:
        raise ToolException(str(err)) from err
    return json.dumps(draft.to_dict())


ALL_TOOLS: list[BaseTool] = [get_positions, get_quote, get_buying_power, draft_order, cancel_draft]
