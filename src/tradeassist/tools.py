"""In-process tools for the trading assistant.

Every tool reads the account from the runtime context that the serving code sets for the
authenticated user. No tool takes an account argument, so the model cannot act on another
account however it is prompted. The only write the model can make is a draft; placing an order
happens in code after the user confirms (see graph.py).
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass

from langchain.tools import ToolRuntime, tool
from langchain_core.messages import ToolMessage
from langchain_core.tools import BaseTool, ToolException
from langgraph.types import Command

from tradeassist.broker import Broker, Side


@dataclass
class Context:
    """Set by the serving code per request, never by the model."""

    account_id: str
    broker: Broker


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


@tool
def draft_order(symbol: str, side: Side, qty: int, runtime: ToolRuntime[Context]) -> Command[None]:
    """Draft a market order for the user to review. It is not sent until the user confirms."""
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
