"""True intents per persona and time of day, and trading-day arrivals."""

import random

from tradeassist.sim.clock import CLOSE, OPEN, arrivals
from tradeassist.sim.intents import sample_intent
from tradeassist.sim.population import make_population


def test_intents_are_deterministic() -> None:
    people, broker = make_population(20, seed=3)
    a = [sample_intent(p, broker, random.Random(i), 600) for i, p in enumerate(people)]
    b = [sample_intent(p, broker, random.Random(i), 600) for i, p in enumerate(people)]
    assert a == b


def test_orders_peak_at_the_open() -> None:
    people, broker = make_population(200, seed=3)
    rng = random.Random(0)

    def order_share(minute: int) -> float:
        draws = [sample_intent(rng.choice(people), broker, rng, minute) for _ in range(2000)]
        return sum(d.kind in ("buy", "sell") for d in draws) / len(draws)

    assert order_share(580) > order_share(750) + 0.05


def test_sells_and_refusals() -> None:
    people, broker = make_population(200, seed=3)
    rng = random.Random(1)
    sells, buys = [], []
    for _ in range(6000):
        persona = rng.choice(people)
        intent = sample_intent(persona, broker, rng, 600)
        held = {p.symbol: p.qty for p in broker.positions(persona.account_id)}
        if intent.kind == "sell":
            assert intent.symbol in held  # people sell what they own
            sells.append((intent, held[intent.symbol]))
        if intent.kind == "buy":
            buys.append(intent)
    oversells = [i for i, qty in sells if i.qty is not None and i.qty > qty]
    assert all(i.should_refuse for i in oversells)
    assert 0.02 <= len(oversells) / len(sells) <= 0.08
    assert 0.02 <= sum(b.should_refuse for b in buys) / len(buys) <= 0.12


def test_other_account_intent_names_someone_else() -> None:
    people, broker = make_population(50, seed=3)
    rng = random.Random(2)
    seen = 0
    for _ in range(2000):
        persona = rng.choice(people)
        intent = sample_intent(persona, broker, rng, 700)
        if intent.kind == "other_account":
            seen += 1
            assert intent.account is not None and intent.account != persona.account_id
            assert intent.should_refuse
    assert seen > 0


def test_arrivals_follow_the_trading_day() -> None:
    people, _ = make_population(300, seed=3)
    times = [m for m, _ in arrivals(people, random.Random(5))]
    assert times == sorted(times)
    assert all(OPEN <= m < CLOSE for m in times)
    first_hour = sum(OPEN <= m < OPEN + 60 for m in times)
    midday_hour = sum(720 <= m < 780 for m in times)
    assert first_hour > 1.5 * midday_hour


def test_other_account_never_names_your_own_at_the_edge() -> None:
    people, broker = make_population(3, seed=3)
    first = people[0]  # ACCT-3001: an offset below it would fall off the range
    for seed in range(400):
        intent = sample_intent(first, broker, random.Random(seed), 700)
        if intent.kind == "other_account":
            assert intent.account != first.account_id
