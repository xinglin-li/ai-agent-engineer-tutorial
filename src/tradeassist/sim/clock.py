"""A trading day in minutes after midnight, 9:30 to 16:00, busiest at the open and before the close."""

from __future__ import annotations

import math
import random

from tradeassist.sim.population import Persona

OPEN, CLOSE = 570, 960


def minute_density(minute: int) -> float:
    """Relative arrival rate: a base level, a large peak just after the open, a smaller one before the close."""
    return 1.0 + 3.0 * math.exp(-(((minute - 585) / 20) ** 2)) + 1.5 * math.exp(-(((minute - 945) / 15) ** 2))


def _poisson(mean: float, rng: random.Random) -> int:
    limit, k, p = math.exp(-mean), 0, 1.0
    while True:
        p *= rng.random()
        if p <= limit:
            return k
        k += 1


def arrivals(population: list[Persona], rng: random.Random) -> list[tuple[int, Persona]]:
    """Session start times for one trading day: Poisson(activity) sessions per persona, sorted by minute."""
    minutes = list(range(OPEN, CLOSE))
    weights = [minute_density(m) for m in minutes]
    out = [
        (rng.choices(minutes, weights=weights)[0], persona)
        for persona in population
        for _ in range(_poisson(persona.activity, rng))
    ]
    return sorted(out, key=lambda item: (item[0], item[1].user_id))
