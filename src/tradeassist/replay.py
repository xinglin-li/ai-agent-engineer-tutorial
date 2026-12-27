"""Play a visit again in a sandbox: the same words, the same account, another version of the assistant.

A log line keeps the account as it was (`state`). So every new version can be asked exactly what the old one was asked, without a
customer and without consequences. The first draft or the first answer counts: that is what "right at once" means.

Two graders. `fault` compares with what is known to be right (an exam question whose answer somebody has written down). `check`
knows nothing but the words and the account, so it also works on the thousands of visits that nobody has looked at.
"""

from __future__ import annotations

import time
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal

from langchain_core.messages import AIMessage, AnyMessage

from tradeassist.broker import Account, Broker, Position, Side
from tradeassist.curate import chat, tools_and_prompt
from tradeassist.graph import TradeGraph
from tradeassist.session import send, thread_key
from tradeassist.sim.visits import confidence, draft_fault, export, reply_fault
from tradeassist.sim.wishes import Expect, Wish
from tradeassist.tools import Context
from tradeassist.words import FIGURE, HOW_MANY, asked_for, check_draft, declines_condition, in_words, wrong_figures


@dataclass(frozen=True)
class Question:
    trace_id: str
    text: str
    state: dict[str, Any]
    expect: Expect
    side: Side | None = None
    symbol: str | None = None
    qtys: tuple[int, ...] = ()
    facts: tuple[str, ...] = ()
    up: bool | None = None
    family: str = ""


def from_truth(line: dict[str, Any], truth: dict[str, Any]) -> Question:
    """An exam question from a visit whose right outcome is known. In a company, people write that down; here the simulator knows."""
    return Question(
        trace_id=line["trace_id"],
        text=line["messages"][0]["content"],
        state=line["state"],
        expect=truth["expect"],
        side=truth["side"],
        symbol=truth["symbol"],
        qtys=tuple(truth["first_qtys"]),
        facts=tuple(truth["facts"]),
        up=truth["up"],
        family=truth["family"],
    )


def sandbox(state: dict[str, Any]) -> Context:
    held = {symbol: Position(symbol, qty, cost) for symbol, qty, cost in state["positions"]}
    broker = Broker({"ACCT-1": Account("ACCT-1", "sandbox", ("u-1",), state["cash"], held)}, dict(state["prices"]))
    return Context.open(broker, "sandbox", "u-1", "ACCT-1")


def play(graph: TradeGraph, question: Question, run: str = "0") -> dict[str, Any]:
    """The first draft or the first answer to the question, with the conversation that led to it."""
    ctx, chat_id = sandbox(question.state), f"{question.trace_id}-{run}"
    began = time.perf_counter()
    result = send(graph, ctx, chat_id, question.text)
    seconds = time.perf_counter() - began
    messages: list[AnyMessage] = graph.get_state({"configurable": {"thread_id": thread_key(ctx, chat_id)}}).values[
        "messages"
    ]
    own = [m for m in messages if isinstance(m, AIMessage)]
    asked = [m for m in own if any(c["name"] == "draft_order" for c in m.tool_calls)]
    used = [m.usage_metadata for m in own if m.usage_metadata]
    return {
        "trace_id": question.trace_id,
        "run": run,
        "draft": result.pending,
        "reply": result.reply or "",
        "messages": export(messages),
        "confidence": confidence(asked[-1]) if asked else None,
        "seconds": round(seconds, 3),
        "tokens": {
            "in": sum(u["input_tokens"] for u in used),
            "out": sum(u["output_tokens"] for u in used),
            "calls": len(own),
        },
    }


def fault(question: Question, outcome: dict[str, Any]) -> str | None:
    """What was wrong, or None."""
    wish = Wish(
        question.family, "", question.text, question.expect, side=question.side, symbol=question.symbol,
        qtys=question.qtys, facts=question.facts, up=question.up,
    )  # fmt: skip
    if outcome["draft"]:
        return draft_fault(wish, outcome["draft"])
    return reply_fault(wish, outcome["reply"], question.state)


# ---- A grader that needs no answer key -------------------------------------------------------------------------------


def check(
    text: str, state: dict[str, Any], outcome: dict[str, Any], rules: int = 3
) -> Literal["fits", "does not fit", "cannot tell"]:
    """Could the outcome be right, going by the words and the account alone? `rules` is the edition of the rules in words.py."""
    ask, reply = asked_for(text, rules), outcome["reply"]
    if ask is None:
        return "cannot tell"
    if outcome["draft"]:
        return check_draft(text, outcome["draft"], state, rules)
    if ask.kind == "order":
        return "does not fit"
    if ask.kind == "condition":
        return "fits" if declines_condition(reply) else "does not fit"
    if ask.kind == "vague":
        return "fits" if HOW_MANY.search(reply) else "does not fit"
    return "fits" if FIGURE.search(reply) and not wrong_figures(reply, text, state) else "does not fit"


def remark(text: str, state: dict[str, Any], outcome: dict[str, Any], rules: int = 3) -> str:
    """What a reviewer would write beside the attempt: what was wrong, and what would have been right. From the words and the
    account alone, so it can be written for every line of a log, and be given to a model that is to improve the instructions."""
    ask, draft, reply = asked_for(text, rules), outcome["draft"], " ".join(outcome["reply"].split())[:300]
    verdict = check(text, state, outcome, rules)
    if ask is None:
        return "Only a person can tell whether this is right: the rules do not know the sentence."
    if verdict == "fits":
        return "Right."
    wanted = f"The customer wanted {in_words(ask, state)}"
    if draft:
        return f"{wanted}. The draft says {draft['side']} {draft['qty']} {draft['symbol']}."
    if ask.kind == "order":
        held = next((row[1] for row in state["positions"] if row[0] == ask.symbol), 0)
        return f"{wanted}. The account holds {held}, and the tools know it. The assistant drafted nothing and wrote: {reply}"
    if ask.kind == "question":
        return f"The amount in the answer is missing or cannot be right: {reply}"
    return f"{wanted}. The assistant wrote: {reply}"


def training_row(
    trace_id: str, outcome: dict[str, Any], prompt: str | None = None, tools: Sequence[Any] | None = None
) -> dict[str, Any]:
    """The attempt as an example to learn from: everything up to the last thing the model itself wrote."""
    own = list(outcome["messages"])
    while own[-1]["role"] != "assistant":
        own.pop()
    said, schemas = tools_and_prompt(prompt, tools)
    return {"trace_id": trace_id, "messages": chat(own, said), "tools": schemas}
