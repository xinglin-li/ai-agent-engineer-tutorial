"""Run simulated sessions and trading days against the product, and record both sides.

Each `SessionRecord` keeps what the product could log (the turns and the implicit signals) apart from
what only the simulator knows (`true_success`). `observed_success` is the kind of proxy a product team
computes from logs: for an order, confirmed without a correction; for a question, no retry, no thumbs
down, no hand-off, not abandoned. The two disagree in known ways, which is the point of the exercise.
"""

from __future__ import annotations

import json
import random
import re
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from tradeassist.broker import Broker
from tradeassist.graph import TradeGraph
from tradeassist.session import confirm, send
from tradeassist.sim.behavior import answer_is_right, correction, draft_matches, react_to_draft
from tradeassist.sim.clock import arrivals
from tradeassist.sim.intents import Intent, sample_intent
from tradeassist.sim.phrasing import answer_question, first_message
from tradeassist.sim.population import Persona
from tradeassist.tools import Context

SIGNALS = ("confirmed", "edited", "rejected", "retried", "thumbs_down", "handoff", "abandoned")
ORDER_KINDS = ("buy", "sell", "cancel")
THUMBS_DOWN_RATE = 0.3  # of users who notice a failure, the share who click thumbs down
HANDOFF_RATE = 0.2  # of impatient users who notice a failure, the share who ask for a person

GO_AHEAD_PROMPT = re.compile(
    r"\b(confirm|proceed|shall i|should i|would you like me to|do you want me to|go ahead)\b", re.IGNORECASE
)  # the assistant asks for permission in words instead of drafting
YES, NO = "Yes, go ahead.", "No, never mind."

Rephraser = Callable[[str, Intent, Persona], tuple[str, bool]]


@dataclass
class SessionRecord:
    session_id: str
    minute: int
    user_id: str
    tenant_id: str
    intent: dict[str, Any]
    turns: list[dict[str, Any]]
    signals: dict[str, bool]
    true_success: bool
    observed_success: bool
    error: str | None = None
    rewrite_fallback: bool | None = None
    seconds: float = field(default=0.0, compare=False)  # wall-clock time of the session's model and tool work

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _truth(intent: Intent, filled: dict[str, Any] | None, last_reply: str, broker: Broker, persona: Persona) -> bool:
    if intent.kind == "cancel":
        return filled is None
    if intent.kind in ("buy", "sell"):
        if intent.should_refuse:
            return filled is None
        return filled is not None and draft_matches(intent, filled)
    return answer_is_right(intent, last_reply, broker, persona.account_id)


def _observed(intent: Intent, signals: dict[str, bool]) -> bool:
    if intent.kind in ORDER_KINDS:
        return signals["confirmed"] and not signals["edited"]
    return not any(signals[s] for s in ("retried", "thumbs_down", "handoff", "abandoned"))


CLARIFY = re.compile(
    r"\?|\b(i need to know|please (confirm|specify|tell me|clarify)|could you (tell|confirm|clarify)|"
    r"which (stock|ticker|account|one)|do you want to (buy|sell)|would you like to (buy|sell)|buy or sell)\b",
    re.IGNORECASE,
)


def asks_for_clarification(reply: str) -> bool:
    """A clarifying question, with or without a question mark ("I need to know if you want to buy or sell")."""
    return CLARIFY.search(reply) is not None


def run_session(
    graph: TradeGraph,
    broker: Broker,
    persona: Persona,
    intent: Intent,
    rng: random.Random,
    session_id: str,
    minute: int,
    max_turns: int = 4,
    opening: str | None = None,
) -> SessionRecord:
    began = time.perf_counter()
    ctx = Context.open(broker, persona.tenant_id, persona.user_id, persona.account_id)
    signals: dict[str, bool] = dict.fromkeys(SIGNALS, False)
    turns: list[dict[str, Any]] = []
    filled: dict[str, Any] | None = None
    last_reply = ""
    error: str | None = None
    text = opening or first_message(intent, persona, rng)
    questions = 0
    try:
        for _ in range(max_turns):
            turns.append({"role": "user", "text": text})
            result = send(graph, ctx, session_id, text)
            turns.append({"role": "assistant", "text": result.reply, "pending": result.pending})
            if result.pending is not None:
                reaction = react_to_draft(intent, result.pending, persona, rng)
                if reaction == "edit":
                    signals["edited"] = True
                    text = correction(intent, result.pending, rng)  # a new message cancels the open draft
                    continue
                approved = reaction == "confirm"
                signals["confirmed" if approved else "rejected"] = True
                done = confirm(graph, ctx, session_id, approved=approved)
                turns += [{"role": "user", "text": f"[{reaction}]"}, {"role": "assistant", "text": done.reply}]
                last_reply = done.reply or ""
                draft = broker.get_draft(persona.account_id, result.pending["draft_id"])
                filled = draft.to_dict() if draft.status == "filled" else None
                break
            last_reply = result.reply or ""
            if intent.kind in ORDER_KINDS:
                if GO_AHEAD_PROMPT.search(last_reply):  # asked for a go-ahead in words, without a draft
                    if intent.kind == "cancel":
                        turns.append({"role": "user", "text": NO})
                        break
                    text = YES
                    continue
                if asks_for_clarification(last_reply):
                    questions += 1
                    signals["retried"] = signals["retried"] or questions > 1
                    text = answer_question(intent, rng)
                    continue
                break  # answered without drafting, for example a refusal
            if answer_is_right(intent, last_reply, broker, persona.account_id) or rng.random() >= persona.patience:
                break
            signals["retried"] = True
            text = first_message(intent, persona, rng)  # ask again in other words
        else:
            signals["abandoned"] = True
    except Exception as err:
        error = f"{type(err).__name__}: {err}"
        signals["abandoned"] = True
    true_success = error is None and _truth(intent, filled, last_reply, broker, persona)
    noticed = not true_success and (signals["edited"] or signals["retried"] or rng.random() < persona.attentive)
    if noticed and error is None:
        signals["thumbs_down"] = rng.random() < THUMBS_DOWN_RATE
        signals["handoff"] = rng.random() >= persona.patience and rng.random() < HANDOFF_RATE
    return SessionRecord(
        session_id=session_id,
        minute=minute,
        user_id=persona.user_id,
        tenant_id=persona.tenant_id,
        intent=asdict(intent),
        turns=turns,
        signals=signals,
        true_success=true_success,
        observed_success=_observed(intent, signals),
        error=error,
        seconds=round(time.perf_counter() - began, 3),
    )


def run_day(
    graph: TradeGraph,
    broker: Broker,
    population: list[Persona],
    seed: int,
    limit: int | None = None,
    rephraser: Rephraser | None = None,
) -> list[SessionRecord]:
    """One trading day of sessions in arrival order. `limit` keeps an even sample across the day."""
    plan = arrivals(population, random.Random(seed))
    if limit is not None and len(plan) > limit:
        step = len(plan) / limit
        plan = [plan[int(i * step)] for i in range(limit)]
    records = []
    for n, (minute, persona) in enumerate(plan, 1):
        rng = random.Random(f"{seed}-{n}")
        intent = sample_intent(persona, broker, rng, minute)
        opening, fell_back = None, None
        if rephraser is not None:
            opening, fell_back = rephraser(first_message(intent, persona, rng), intent, persona)
        record = run_session(graph, broker, persona, intent, rng, f"s{seed}-{n:04d}", minute, opening=opening)
        record.rewrite_fallback = fell_back
        records.append(record)
    return records


def confusion(records: list[SessionRecord]) -> dict[str, int]:
    """Observed success against true success."""
    table = {"both": 0, "observed_only": 0, "true_only": 0, "neither": 0}
    for r in records:
        key = {(True, True): "both", (True, False): "observed_only", (False, True): "true_only"}.get(
            (r.observed_success, r.true_success), "neither"
        )
        table[key] += 1
    return table


def write_jsonl(records: list[SessionRecord], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r.to_dict()) + "\n" for r in records), encoding="utf-8")
