"""Later versions of the order tools, and what the log of version 1 taught us about them.

Version 1 looks things up and leaves every calculation to the model. In a week of customers who speak plainly it asked people how many
shares they held, and it was wrong about most gains and losses, by a few dollars each time.

The first repair was the obvious one, `FOUR_WAYS`: the model passes an amount on as the customer said it (shares, a fraction, shares to
keep, or dollars), and code does the arithmetic. The arithmetic was right from then on. But the assistant asked even more questions than
before, and a small model now had four ways to fill in a form and sometimes took the wrong one: "Dump 40 NVDA" became `fraction=0.4`.
Better instructions alone did more good (notebook 25).

So version 2 keeps the simple form, a number of shares. Code calculates where the model had been wrong, in the gains. The instructions
say what to look up instead of asking. And `checked` compares every draft with the customer's words before the customer sees it.
Version 3 adds one tool with one job, for "bring Apple down to 10% of my portfolio", and two more figures that the model had still
worked out in its head: the value of everything together, and the gain of a single share.
"""

from __future__ import annotations

import functools
import json
import math
from collections.abc import Callable, Sequence
from typing import Any

from langchain.tools import ToolRuntime, tool
from langchain_core.messages import HumanMessage, ToolMessage
from langchain_core.tools import BaseTool, StructuredTool, ToolException
from langgraph.types import Command

from tradeassist import tools as first
from tradeassist.broker import Side
from tradeassist.instructions import BY_HAND, MANNERS, PROMPT_2, PROMPT_3, PROMPT_FOUR_WAYS
from tradeassist.tools import ONE_DRAFT_AT_A_TIME, Context, cancel_draft, drafts_requested, get_buying_power, get_quote
from tradeassist.words import asked_for, check_draft, in_words

# ---- Positions with what they are worth ------------------------------------------------------------------------------


def _positions(ctx: Context) -> list[dict[str, Any]]:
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
    return rows


@tool
def get_positions(runtime: ToolRuntime[Context]) -> str:
    """List the user's positions: shares, average cost, price, value, and the gain or loss in dollars and percent."""
    return json.dumps(_positions(runtime.context))


TOOLS_2: list[BaseTool] = [get_positions, get_quote, get_buying_power, first.draft_order, cancel_draft]


# ---- A share of the whole account ------------------------------------------------------------------------------------


@tool
def rebalance(symbol: str, percent: float, runtime: ToolRuntime[Context]) -> str:
    """What to buy or sell so that a stock makes up this percent of the whole account, cash included. "Down to 10% of my portfolio"
    is percent=10. Nothing is drafted: pass the side and the shares on to draft_order."""
    ctx, symbol = runtime.context, symbol.upper()
    try:
        if not 0 <= percent <= 100:
            raise ValueError("percent must be between 0 and 100")
        price = ctx.broker.quote(symbol)
        held = {p.symbol: p.qty for p in ctx.broker.positions(ctx.account_id)}
        whole = ctx.broker.buying_power(ctx.account_id) + sum(n * ctx.broker.quote(s) for s, n in held.items())
        now = held.get(symbol, 0) * price
        missing = whole * percent / 100 - now
        shares = math.floor(abs(missing) / price + 1e-9)
        if shares < 1:
            raise ValueError(
                f"{symbol} is {now / whole:.1%} of the account already; one share more would miss the goal"
            )
    except ValueError as err:
        raise ToolException(str(err)) from err
    side: Side = "buy" if missing > 0 else "sell"
    return json.dumps(
        {
            "symbol": symbol,
            "side": side,
            "shares": shares,
            "price": price,
            "account_value": round(whole, 2),
            "percent_now": round(100 * now / whole, 1),
        }
    )


@tool("get_positions")
def positions_and_total(runtime: ToolRuntime[Context]) -> str:
    """List the user's positions: shares, average cost, price, value, the gain or loss in dollars and percent, and for one share.
    With the value of all of them together."""
    rows = [{**p, "gain_per_share": round(p["price"] - p["avg_cost"], 2)} for p in _positions(runtime.context)]
    return json.dumps({"positions": rows, "total_value": round(sum(p["value"] for p in rows), 2)})


TOOLS_3: list[BaseTool] = [positions_and_total, *TOOLS_2[1:], rebalance]


# ---- The repair that looked right: four ways to give an amount -------------------------------------------------------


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


FOUR_WAYS: list[BaseTool] = [get_positions, get_quote, get_buying_power, estimate_order, draft_order, cancel_draft]


# ---- The check between the model and the customer --------------------------------------------------------------------


def checked(tools: Sequence[BaseTool], rules: int) -> list[BaseTool]:
    """The same tools, but every draft is compared with the customer's last message before anybody sees it.

    No instruction rules out that "44" becomes "all"; a comparison does. `rules` is the edition of the rules in words.py. What they
    do not know passes, and what they misread is refused."""
    out = []
    for t in tools:
        if t.name != "draft_order":
            out.append(t)
            continue
        assert isinstance(t, StructuredTool)
        plain = t.func
        assert plain is not None

        @functools.wraps(plain)
        def compare(
            *args: Any, runtime: ToolRuntime[Context], plain: Callable[..., Any] = plain, **kwargs: Any
        ) -> Command[None]:
            ctx = runtime.context
            result: Command[None] = plain(*args, runtime=runtime, **kwargs)
            assert isinstance(result.update, dict)
            draft = result.update["draft"]
            said = next((str(m.text) for m in reversed(runtime.state["messages"]) if isinstance(m, HumanMessage)), "")
            state = ctx.broker.snapshot(ctx.account_id)
            if check_draft(said, draft, state, rules) != "does not fit":
                return result
            ctx.broker.cancel_draft(ctx.account_id, draft["draft_id"])
            ask = asked_for(said, rules)
            assert ask is not None
            wrong = f"{draft['side']} {draft['qty']} {draft['symbol']}"
            raise ToolException(f"This would {wrong}. The user wants {in_words(ask, state)}. Nothing was drafted.")

        out.append(t.model_copy(update={"func": compare}))
    return out


__all__ = [
    "BY_HAND",
    "FOUR_WAYS",
    "MANNERS",
    "PROMPT_2",
    "PROMPT_3",
    "PROMPT_FOUR_WAYS",
    "TOOLS_2",
    "TOOLS_3",
    "checked",
    "shares_for",
]
