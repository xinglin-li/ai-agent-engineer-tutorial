"""Simulated users: who they are, how they behave, and one brokerage account each.

Traits drive behavior in `behavior.py`: patience (how long before giving up), attentive (the chance
of noticing a wrong draft before confirming), edits (once a wrong draft is noticed, the chance of
correcting it rather than rejecting it), style (how messages are written) and activity (sessions per
trading day). The product never sees these traits.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Literal, cast

from tradeassist.broker import QUOTES, Account, Broker, Position

Risk = Literal["conservative", "balanced", "aggressive"]
Style = Literal["plain", "terse", "typos"]

CASH_BY_RISK: dict[Risk, float] = {"conservative": 5_000.0, "balanced": 25_000.0, "aggressive": 100_000.0}
ADVISOR = "u-carol"  # harbor's advisor holds a grant on every harbor client's account


@dataclass(frozen=True)
class Persona:
    user_id: str
    tenant_id: str
    account_id: str
    risk: Risk
    patience: float
    attentive: float
    edits: float
    style: Style
    activity: float


def make_population(n: int, seed: int, first: int = 1) -> tuple[list[Persona], Broker]:
    """n personas, every fifth at harbor and the rest at northbrook, each with an account holding 1 to 4 symbols.

    They are numbered from `first` on, so that the customers of several groups can stand in one log."""
    rng = random.Random(seed)
    symbols = sorted(QUOTES)
    people: list[Persona] = []
    accounts: dict[str, Account] = {}
    for i in range(first, first + n):
        tenant = "harbor" if i % 5 == 0 else "northbrook"  # an exact 80/20 mix, not a random one
        risk = cast(Risk, rng.choices(["conservative", "balanced", "aggressive"], weights=[0.3, 0.5, 0.2])[0])
        style = cast(Style, rng.choices(["plain", "terse", "typos"], weights=[0.6, 0.25, 0.15])[0])
        persona = Persona(
            user_id=f"u-{i:04d}",
            tenant_id=tenant,
            account_id=f"ACCT-{3000 + i}",
            risk=risk,
            patience=round(rng.uniform(0.2, 1.0), 2),
            attentive=round(rng.uniform(0.5, 1.0), 2),
            edits=round(rng.uniform(0.3, 0.9), 2),
            style=style,
            activity=round(rng.uniform(0.3, 2.0), 2),
        )
        held = rng.sample(symbols, k=rng.randint(1, 4))
        positions = {
            s: Position(s, rng.randint(5, 100), round(QUOTES[s] * rng.uniform(0.7, 1.2), 2)) for s in sorted(held)
        }
        users = (persona.user_id, ADVISOR) if tenant == "harbor" else (persona.user_id,)
        cash = round(CASH_BY_RISK[risk] * rng.uniform(0.5, 1.5), 2)
        accounts[persona.account_id] = Account(persona.account_id, tenant, users, cash, positions)
        people.append(persona)
    return people, Broker(accounts, dict(QUOTES))
