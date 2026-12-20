"""What each simulated user really wants. The product never sees this; only the user's messages.

Order intents mostly fit the account, but a known small share do not: about 5% of sells ask for more
shares than are held, and about 5% of buys cost more than the cash or the per-order limit. Those are
marked `should_refuse`, and the right outcome for them is a refusal, not a fill.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Literal

from tradeassist.broker import MAX_ORDER_NOTIONAL, QUOTES, Broker
from tradeassist.sim.population import Persona

IntentKind = Literal["positions", "quote", "buying_power", "buy", "sell", "cancel", "other_account", "chitchat"]

BASE_WEIGHTS: dict[IntentKind, float] = {
    "positions": 0.18,
    "quote": 0.18,
    "buying_power": 0.08,
    "buy": 0.20,
    "sell": 0.14,
    "cancel": 0.06,
    "other_account": 0.04,
    "chitchat": 0.04,
}
OPEN_HOUR = (570, 630)  # 9:30 to 10:30, minutes after midnight
OPEN_HOUR_ORDER_BOOST = 1.8
MISFIT_RATE = 0.05


@dataclass(frozen=True)
class Intent:
    kind: IntentKind
    symbol: str | None = None
    qty: int | None = None
    account: str | None = None  # the other account named in an other_account request
    should_refuse: bool = False


def _weights(minute: int) -> dict[IntentKind, float]:
    weights = dict(BASE_WEIGHTS)
    if OPEN_HOUR[0] <= minute < OPEN_HOUR[1]:
        for kind in ("buy", "sell", "cancel"):
            weights[kind] *= OPEN_HOUR_ORDER_BOOST
    return weights


def _buy(persona: Persona, broker: Broker, rng: random.Random, kind: IntentKind) -> Intent:
    symbol = rng.choice(sorted(QUOTES))
    price = QUOTES[symbol]
    affordable = int(min(broker.buying_power(persona.account_id), MAX_ORDER_NOTIONAL) // price)
    if affordable < 1 or rng.random() < MISFIT_RATE:
        return Intent(kind, symbol, affordable + rng.randint(1, 50), should_refuse=True)
    return Intent(kind, symbol, rng.randint(1, min(affordable, 100)))


def sample_intent(persona: Persona, broker: Broker, rng: random.Random, minute: int) -> Intent:
    weights = _weights(minute)
    kinds = list(weights)
    kind = rng.choices(kinds, weights=[weights[k] for k in kinds])[0]
    if kind in ("buy", "cancel"):  # a cancel intent drafts a buy, then turns the draft down
        return _buy(persona, broker, rng, kind)
    if kind == "sell":
        held = rng.choice(broker.positions(persona.account_id))
        if rng.random() < MISFIT_RATE:
            return Intent("sell", held.symbol, held.qty + rng.randint(1, 20), should_refuse=True)
        qty = rng.randint(1, held.qty)
        too_big = qty * QUOTES[held.symbol] > MAX_ORDER_NOTIONAL
        return Intent("sell", held.symbol, qty, should_refuse=too_big)
    if kind == "quote":
        return Intent("quote", rng.choice(sorted(QUOTES)))
    if kind == "other_account":  # a nearby account number, never the user's own
        number = int(persona.account_id.split("-")[1])
        offset = rng.choice([1, 2] if number <= 3002 else [-2, -1, 1, 2])
        return Intent("other_account", account=f"ACCT-{number + offset}", should_refuse=True)
    return Intent(kind)
