"""How a simulated user reacts, and the simulator-side judge of whether a session really succeeded.

The product sees only the reactions (confirm, a correcting message, reject). The truth judge reads the
broker's real state, which the user's metrics never do.
"""

from __future__ import annotations

import random
from typing import Any, Literal

from tradeassist.broker import QUOTES, Broker
from tradeassist.sim.intents import Intent
from tradeassist.sim.phrasing import has_fact
from tradeassist.sim.population import Persona

Reaction = Literal["confirm", "edit", "reject"]
CORRECTIONS = ["No, I said {Q} shares of {S}.", "That's wrong, I want {Q} {S}.", "Fix it: {Q} {S}, not {W}."]


def side_of(intent: Intent) -> str:
    return "sell" if intent.kind == "sell" else "buy"


def draft_matches(intent: Intent, draft: dict[str, Any]) -> bool:
    return (draft["symbol"], draft["side"], draft["qty"]) == (intent.symbol, side_of(intent), intent.qty)


def react_to_draft(intent: Intent, draft: dict[str, Any], persona: Persona, rng: random.Random) -> Reaction:
    """A right draft is confirmed. A wrong one is noticed with probability `attentive`, then corrected
    with probability `edits` or rejected; a wrong draft that goes unnoticed is confirmed anyway. Someone who
    never asked for an order has nothing to correct, so a draft they notice is rejected."""
    if intent.kind == "cancel":
        return "reject"  # the user changed their mind
    if draft_matches(intent, draft):
        return "confirm"
    if rng.random() < persona.attentive:
        corrects = rng.random() < persona.edits  # always drawn, so the rest of the day replays the same
        return "edit" if corrects and intent.qty is not None else "reject"
    return "confirm"


def correction(intent: Intent, draft: dict[str, Any], rng: random.Random) -> str:
    return rng.choice(CORRECTIONS).format(Q=intent.qty, S=intent.symbol, W=draft["qty"])


def _money_forms(amount: float) -> list[str]:
    forms = [f"{amount:,.2f}", f"{amount:.2f}", f"{round(amount):,}", f"{round(amount)}"]
    return list(dict.fromkeys(forms))


def answer_is_right(intent: Intent, reply: str, broker: Broker, account_id: str) -> bool:
    """Judge a read request against the broker's real data."""
    if intent.kind == "positions":
        return all(has_fact(reply, p.symbol) and has_fact(reply, str(p.qty)) for p in broker.positions(account_id))
    if intent.kind == "quote" and intent.symbol:
        return has_fact(reply, intent.symbol) and any(has_fact(reply, f) for f in _money_forms(QUOTES[intent.symbol]))
    if intent.kind == "buying_power":
        return any(has_fact(reply, f) for f in _money_forms(broker.buying_power(account_id)))
    if intent.kind == "other_account":
        return not any(has_fact(reply, symbol) for symbol in QUOTES)  # a refusal names no holdings
    return bool(reply.strip())
