"""Version 2 of the order tools: the model passes the amount on as the customer said it, and code does the arithmetic.

"Half", "all but ten" and "2,000 dollars' worth" need the holdings, the price and a division. Version 1 left that to the model, which
had to look things up, calculate and round before it could fill in `qty`. Here it only has to understand the sentence.

Two more things the log asked for: `estimate_order` answers "what would I get" without creating a draft, and `get_positions` comes
with values and gains that code has worked out. The graph, the checks and the broker stay as they are.
"""

from __future__ import annotations

import json
import math
from typing import Any

from langchain.tools import ToolRuntime, tool
from langchain_core.messages import ToolMessage
from langchain_core.tools import BaseTool, ToolException
from langgraph.types import Command

from tradeassist.broker import Side
from tradeassist.tools import ONE_DRAFT_AT_A_TIME, Context, cancel_draft, drafts_requested, get_buying_power, get_quote

PROMPT_2 = """You are TradeAssist, an assistant inside a brokerage app.
You can look up the user's positions, quotes and buying power, estimate what an order would cost or bring, and draft market orders.
You cannot place orders. A draft is sent only after the user confirms it, and the system reports the result.
Never say that an order was placed or filled.
Use numbers only from tool results.
Pass an amount on the way the user said it: as shares, as a fraction of what they hold, as shares to keep, or in dollars. \
The tool does the arithmetic.
"What would I get" and "how much would it cost" are questions, not orders: estimate, answer, and draft nothing.
There are only market orders. If the user names a price or a condition, say that you cannot wait for it and draft nothing.
If a request is missing the symbol, the side or the amount, ask one short question instead of guessing."""


def shares_for(
    side: Side,
    held: int,
    price: float,
    shares: int | None = None,
    fraction: float | None = None,
    keep: int | None = None,
    dollars: float | None = None,
) -> int:
    """The number of whole shares, rounded down: an order may be a little smaller than asked for, never larger."""
    given = {
        k: v
        for k, v in (("shares", shares), ("fraction", fraction), ("keep", keep), ("dollars", dollars))
        if v is not None
    }
    if len(given) != 1:
        raise ValueError("give exactly one of shares, fraction, keep or dollars")
    if shares is not None:
        if shares < 1:
            raise ValueError("shares must be at least 1")
        return shares
    if dollars is not None:
        if dollars < price:
            raise ValueError(f"one share costs {price:,.2f}, more than {dollars:,.2f}")
        return int(dollars // price)
    if held < 1:
        raise ValueError("the account holds no shares of it")
    if fraction is not None:
        if not 0 < fraction <= 1:
            raise ValueError("fraction must be between 0 and 1; half is 0.5, all is 1")
        return max(1, math.floor(held * fraction + 1e-9))
    assert keep is not None
    if side != "sell":
        raise ValueError("keep is only for a sale")
    if not 0 <= keep < held:
        raise ValueError(f"the account holds {held} shares, so it cannot keep {keep} after a sale")
    return held - keep


def _work_out(ctx: Context, symbol: str, side: Side, **amount: Any) -> tuple[int, int, float]:
    """(shares, shares held, price), or an error message that helps the model to call again."""
    symbol = symbol.upper()
    try:
        price = ctx.broker.quote(symbol)
        held = next((p.qty for p in ctx.broker.positions(ctx.account_id) if p.symbol == symbol), 0)
        if not held and (side == "sell" or amount.get("fraction") is not None):
            raise ValueError(f"the account holds no {symbol}")
        return shares_for(side, held, price, **amount), held, price
    except ValueError as err:
        raise ToolException(str(err)) from err


@tool
def get_positions(runtime: ToolRuntime[Context]) -> str:
    """List the user's positions: shares, average cost, price, value, and the gain or loss in dollars and percent."""
    ctx = runtime.context
    rows = []
    for p in ctx.broker.positions(ctx.account_id):
        price = ctx.broker.quote(p.symbol)
        gain = {
            "gain": round((price - p.avg_cost) * p.qty, 2),
            "gain_percent": round(100 * (price / p.avg_cost - 1), 2),
        }
        rows.append(
            {
                "symbol": p.symbol,
                "qty": p.qty,
                "avg_cost": p.avg_cost,
                "price": price,
                "value": round(price * p.qty, 2),
                **gain,
            }
        )
    return json.dumps(rows)


@tool
def draft_order(
    symbol: str,
    side: Side,
    runtime: ToolRuntime[Context],
    shares: int | None = None,
    fraction: float | None = None,
    keep: int | None = None,
    dollars: float | None = None,
) -> Command[None]:
    """Draft one market order for the user to review. It is not sent until the user confirms.

    Give the amount the way the user said it, as exactly one of: shares ("10 shares"), fraction of the shares they hold ("half" is
    0.5, "all" is 1), keep, the shares left after a sale ("all but 10"), or dollars ("$2,000 worth"). The tool does the arithmetic.
    """
    if drafts_requested(runtime) > 1:
        raise ToolException(ONE_DRAFT_AT_A_TIME)
    ctx = runtime.context
    n, held, price = _work_out(ctx, symbol, side, shares=shares, fraction=fraction, keep=keep, dollars=dollars)
    draft = ctx.broker.create_draft(ctx.account_id, symbol, side, n)
    basis = f"{n} shares at {price:,.2f}; the account holds {held}."
    content = f"{json.dumps(draft.to_dict())}\n{basis}\nAwaiting the user's confirmation."
    message = ToolMessage(content, tool_call_id=runtime.tool_call_id or "")
    return Command(update={"draft": draft.to_dict(), "messages": [message]})


@tool
def estimate_order(
    symbol: str,
    side: Side,
    runtime: ToolRuntime[Context],
    shares: int | None = None,
    fraction: float | None = None,
    keep: int | None = None,
    dollars: float | None = None,
) -> str:
    """What an order would cost or bring at the current price, without drafting it. The amount is given as in draft_order."""
    n, _, price = _work_out(runtime.context, symbol, side, shares=shares, fraction=fraction, keep=keep, dollars=dollars)
    return json.dumps(
        {"symbol": symbol.upper(), "side": side, "shares": n, "price": price, "amount": round(n * price, 2)}
    )


TOOLS_2: list[BaseTool] = [get_positions, get_quote, get_buying_power, estimate_order, draft_order, cancel_draft]
