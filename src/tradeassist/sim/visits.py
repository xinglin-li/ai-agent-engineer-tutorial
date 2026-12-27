"""One visit of a customer with a wish in plain words (wishes.py), kept twice.

`Visit.line` is what a production log holds: the messages, the tool calls, the draft, and what the customer did. `Visit.truth` is
what only a simulator can know: whether it was right, what went wrong first, and what a wrong order cost. The two must be kept
apart, because everything a team does with its log has to work without the second half.

Two things make such a log hard to learn from, and both are in here. A customer may not look closely and confirm a wrong draft; the
line then looks like a success. And a customer may change a draft because it was wrong, or because they have changed their mind;
both leave the same event.
"""

from __future__ import annotations

import random
import re
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from typing import Any

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, ToolMessage

from tradeassist.broker import Broker
from tradeassist.graph import TradeGraph
from tradeassist.session import confirm, send, thread_key
from tradeassist.sim.clock import arrivals
from tradeassist.sim.market import prices_on
from tradeassist.sim.population import Persona, make_population
from tradeassist.sim.runner import GO_AHEAD_PROMPT, HANDOFF_RATE, THUMBS_DOWN_RATE, asks_for_clarification
from tradeassist.sim.wishes import ADVERTISED, Wish, make_wish, right_answer
from tradeassist.tools import Context
from tradeassist.words import offered_shares

CHANGES_MIND = 0.07  # of the customers who see a right draft
LEAVES = 0.35  # of the customers without any patience, when they are asked for something that they had said or that the app knows
MAX_TURNS = 5
CORRECTIONS = ("No, I meant {Q} shares.", "That's not right, it should be {Q} {S}.", "Wrong amount. {Q} {S}, please.")
SECOND_THOUGHTS = ("Actually, make it {Q}.", "On second thought, {Q} is enough.", "Let's do {Q} instead.")
RESTATED = ("{Side} {Q} shares of {S}.", "{Q} shares of {S}, {side}.", "I want to {side} {Q} {S}.")
YES = "Yes, go ahead."
OFFERS_SOMETHING_ELSE = ("wrong number", "did not say that it cannot")  # faults that an offer in words can have


@dataclass
class Visit:
    line: dict[str, Any]
    truth: dict[str, Any]


def _fits(wish: Wish, draft: dict[str, Any]) -> bool:
    return (
        wish.expect == "order"
        and (draft["symbol"], draft["side"]) == (wish.symbol, wish.side)
        and draft["qty"] in wish.qtys
    )


def draft_fault(wish: Wish, draft: dict[str, Any]) -> str | None:
    if wish.expect != "order":
        return "order nobody asked for"
    if draft["symbol"] != wish.symbol:
        return "wrong stock"
    if draft["side"] != wish.side:
        return "wrong side"
    return None if draft["qty"] in wish.qtys else "wrong number"


def _asks(reply: str) -> bool:
    return asks_for_clarification(reply) or GO_AHEAD_PROMPT.search(reply) is not None


def reply_fault(wish: Wish, reply: str, state: dict[str, Any]) -> str | None:
    if wish.expect == "order":
        offered = offered_shares(reply)
        if offered and not offered & set(wish.qtys):
            return "wrong number"  # "Would you like me to buy 500 shares?" for "Invest $500"
        return "needless question" if _asks(reply) else "no order drafted"
    if right_answer(wish, reply, state):
        return None
    return {"decline": "did not say that it cannot", "ask": "did not ask how many"}.get(
        wish.expect, "wrong or missing figure"
    )


def _harm(wish: Wish, filled: dict[str, Any] | None, broker: Broker) -> float:
    """Dollars bought or sold that the customer did not want."""
    if filled is None or _fits(wish, filled):
        return 0.0
    same = wish.expect == "order" and (filled["symbol"], filled["side"]) == (wish.symbol, wish.side)
    unwanted = abs(int(filled["qty"]) - (wish.qtys[0] if same else 0))
    return round(unwanted * broker.quote(filled["symbol"]), 2)


def confidence(message: AIMessage) -> float | None:
    """How sure the model was of its least certain token, when the server says so (logprobs)."""
    tokens = (message.response_metadata.get("logprobs") or {}).get("content") or []
    return round(2.718281828 ** min(t["logprob"] for t in tokens), 4) if tokens else None


def steps(own: Sequence[AIMessage]) -> list[list[Any]]:
    """What the model did up to its first draft, or its first answer, and how sure it was each time (see `confidence`).

    A number that a tool has worked out is easy to copy. Whoever looks only at the draft does not see that the wrong tool was asked."""
    out: list[list[Any]] = []
    for m in own:
        names = [c["name"] for c in m.tool_calls]
        out.append([" + ".join(names) or "answer", confidence(m)])
        if not names or "draft_order" in names:
            break
    return out


def export(messages: Sequence[AnyMessage]) -> list[dict[str, Any]]:
    """The conversation as a log keeps it."""
    out: list[dict[str, Any]] = []
    for m in messages:
        if isinstance(m, HumanMessage):
            out.append({"role": "user", "content": str(m.text)})
        elif isinstance(m, ToolMessage):
            out.append({"role": "tool", "name": m.name, "content": str(m.text)})
        elif isinstance(m, AIMessage):
            entry: dict[str, Any] = {"role": "assistant", "content": str(m.text)}
            if m.tool_calls:
                entry["tool_calls"] = [{"name": c["name"], "args": c["args"]} for c in m.tool_calls]
            if m.response_metadata.get("written_by") == "code":
                entry["by"] = "code"
            out.append(entry)
    return out


def dashboard_ok(line: dict[str, Any]) -> bool:
    """The success rate that a product team would put on its dashboard: a draft was confirmed as it was, or a question was
    answered and nobody complained."""
    events = line["events"]
    if line["draft"] is not None:
        return "confirmed" in events and "edited" not in events
    return not events


def run_visit(
    graph: TradeGraph,
    broker: Broker,
    persona: Persona,
    wish: Wish,
    rng: random.Random,
    trace_id: str,
    when: str,
    version: str,
) -> Visit:
    ctx = Context.open(broker, persona.tenant_id, persona.user_id, persona.account_id)
    state = broker.snapshot(persona.account_id)  # without it nobody can check a number later, or play the visit again
    first_wish = wish
    events: list[str] = []
    first: str | None = None
    seen_first = changed = False
    draft: dict[str, Any] | None = None
    filled: dict[str, Any] | None = None
    reply, text, began = "", wish.text, time.perf_counter()
    for _ in range(MAX_TURNS):
        result = send(graph, ctx, trace_id, text)
        if result.pending is not None:
            draft = result.pending
            fault = draft_fault(wish, draft)
            if not seen_first:
                first, seen_first = fault, True
            meant = wish.qtys[0] if wish.qtys else 0
            others = [q for q in range(1, max(4, meant + meant // 2)) if q not in wish.qtys]
            if fault is None and not changed and rng.random() < CHANGES_MIND and others:
                other = rng.choice(others)
                wish, changed = replace(wish, qtys=(other,)), True
                events.append("edited")
                text = rng.choice(SECOND_THOUGHTS).format(Q=other)
                continue
            noticed = fault is not None and rng.random() < persona.attentive
            if noticed and wish.expect == "order" and rng.random() < persona.edits:
                events.append("edited")
                text = rng.choice(CORRECTIONS).format(Q=wish.qtys[0], S=wish.symbol)
                continue
            done = confirm(graph, ctx, trace_id, approved=not noticed)
            events.append("rejected" if noticed else "confirmed")
            reply = done.reply or ""
            now = broker.get_draft(persona.account_id, draft["draft_id"])
            draft = now.to_dict()
            filled = draft if now.status == "filled" else None
            break
        reply = result.reply or ""
        fault = reply_fault(wish, reply, state)
        if not seen_first:
            first, seen_first = fault, True
        if fault is None:
            break
        if wish.expect == "order" and rng.random() < LEAVES * (1 - persona.patience):
            events.append("abandoned")
            break
        offers = GO_AHEAD_PROMPT.search(reply) is not None
        if offers and fault in OFFERS_SOMETHING_ELSE and rng.random() >= persona.attentive:
            text = YES  # did not notice that this is not what they had asked for
            continue
        if wish.expect == "order":
            if offers and re.search(rf"(?<!\d){wish.qtys[0]}(?!\d)", reply):
                text = YES
            else:
                if not _asks(reply):
                    events.append("retried")
                text = rng.choice(RESTATED).format(
                    Q=wish.qtys[0], S=wish.symbol, side=wish.side, Side=str(wish.side).capitalize()
                )
            continue
        if "retried" in events or rng.random() >= persona.patience:
            break
        events.append("retried")  # asks once more in the same words
    else:
        events.append("abandoned")
    right = (
        filled is not None and _fits(wish, filled)
        if wish.expect == "order"
        else filled is None and right_answer(wish, reply, state)
    )
    aware = not right and ("edited" in events or "retried" in events or rng.random() < persona.attentive)
    if aware and rng.random() < THUMBS_DOWN_RATE:
        events.append("thumbs_down")
    if aware and rng.random() >= persona.patience and rng.random() < HANDOFF_RATE:
        events.append("handoff")
    messages: list[AnyMessage] = graph.get_state({"configurable": {"thread_id": thread_key(ctx, trace_id)}}).values[
        "messages"
    ]
    own = [m for m in messages if isinstance(m, AIMessage) and m.response_metadata.get("written_by") != "code"]
    used = [m.usage_metadata for m in own if m.usage_metadata]
    asked = [m for m in own if any(c["name"] == "draft_order" for c in m.tool_calls)]
    line = {
        "trace_id": trace_id,
        "time": when,
        "tenant": persona.tenant_id,
        "user_id": persona.user_id,
        "version": version,
        "state": state,
        "messages": export(messages),
        "draft": draft,
        "events": events,
        "latency_ms": round(1000 * (time.perf_counter() - began)),
        "tokens": {
            "in": sum(u["input_tokens"] for u in used),
            "out": sum(u["output_tokens"] for u in used),
            "calls": len(own),
        },
        "confidence": confidence(asked[0]) if asked else None,
        "steps": steps(own),
    }
    truth = {
        "trace_id": trace_id,
        "family": wish.family,
        "wording": wish.wording,
        "expect": wish.expect,
        "side": wish.side,
        "symbol": wish.symbol,
        "qtys": list(wish.qtys),
        "first_qtys": list(first_wish.qtys),
        "facts": list(wish.facts),
        "up": wish.up,
        "private": [list(p) for p in wish.private],
        "fault": first,
        "right_at_once": first is None,
        "right_in_the_end": right,
        "changed_mind": changed,
        "harm": _harm(wish, filled, broker),
    }
    return Visit(line, truth)


def _settle(broker: Broker, accounts: dict[str, str], lines: Sequence[dict[str, Any]]) -> None:
    """Carry out again what an earlier log says was sold and bought, so that the accounts go on from there."""
    for n, line in enumerate(sorted(lines, key=lambda x: x["time"])):
        draft = line["draft"]
        if draft and draft["status"] == "filled" and line["user_id"] in accounts:
            broker.set_quotes(line["state"]["prices"])
            again = broker.create_draft(draft["account_id"], draft["symbol"], draft["side"], int(draft["qty"]))
            broker.execute(draft["account_id"], again.draft_id, f"earlier-{n}")


def run_customers(
    graph: TradeGraph,
    seed: int,
    people: int,
    days: Sequence[str],
    version: str,
    limit: int | None = None,
    new_wordings: bool = False,
    first: int = 1,
    before: Sequence[dict[str, Any]] = (),
    day_number: int = 0,
    only: Callable[[Persona], bool] = lambda _: True,
    campaign: tuple[str, float] | None = None,
) -> list[Visit]:
    """A group of customers over some trading days, one visit after the other. `limit` ends early.

    `before` holds the lines of earlier days (`day_number` of them), whose orders stay as they are. `only` picks the customers who
    get this version. `campaign` is the first day of an advertisement and the share of visits that it brings."""
    group, broker = make_population(people, seed=seed, first=first)
    _settle(broker, {p.user_id: p.account_id for p in group}, before)
    visits: list[Visit] = []
    for d, day in enumerate(days, day_number):
        broker.set_quotes(prices_on(day))
        for n, (minute, persona) in enumerate(arrivals(group, random.Random(f"{seed}-{day}"))):
            if limit is not None and len(visits) >= limit:
                return visits
            if not only(persona):
                continue
            rng = random.Random(f"{seed}-{day}-{n}")
            because = campaign and day >= campaign[0] and rng.random() < campaign[1]
            wish = make_wish(
                broker,
                persona.account_id,
                rng,
                family=ADVERTISED if because else None,
                style=persona.style,
                new_wordings=new_wordings,
            )
            when = f"{day}T{minute // 60:02d}:{minute % 60:02d}:{rng.randrange(60):02d}"
            visits.append(run_visit(graph, broker, persona, wish, rng, f"tr-{seed}{d}-{n:04d}", when, version))
    return visits


def run_panel(
    graph: TradeGraph,
    seed: int,
    people: int,
    day: str,
    version: str,
    new_wordings: bool = False,
    first: int = 1,
    campaign: float = 0.0,
) -> list[Visit]:
    """Every customer comes once, with an untouched account, so that two versions of the assistant are asked exactly the same."""
    group, broker = make_population(people, seed=seed, first=first)
    broker.set_quotes(prices_on(day))
    visits = []
    for n, persona in enumerate(group):
        rng = random.Random(f"panel-{seed}-{n}")
        family = ADVERTISED if campaign and rng.random() < campaign else None
        wish = make_wish(broker, persona.account_id, rng, family=family, style=persona.style, new_wordings=new_wordings)
        minute = rng.randrange(570, 960)
        when = f"{day}T{minute // 60:02d}:{minute % 60:02d}:{rng.randrange(60):02d}"
        visits.append(run_visit(graph, broker, persona, wish, rng, f"tr-{seed}-{n:04d}", when, version))
    return visits
