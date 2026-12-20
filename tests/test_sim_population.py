"""The simulated population: personas, one account each, grants and holdings."""

import pytest

from tradeassist.broker import QUOTES
from tradeassist.sim.population import make_population


def test_same_seed_same_population() -> None:
    first, broker_a = make_population(50, seed=7)
    second, broker_b = make_population(50, seed=7)
    assert first == second
    for persona in first:
        assert broker_a.positions(persona.account_id) == broker_b.positions(persona.account_id)
        assert broker_a.buying_power(persona.account_id) == broker_b.buying_power(persona.account_id)


def test_ids_tenants_and_grants() -> None:
    people, broker = make_population(200, seed=7)
    assert people[0].user_id == "u-0001"
    assert people[0].account_id == "ACCT-3001"
    assert sum(p.tenant_id == "northbrook" for p in people) == 160
    for persona in people[:20]:
        broker.authorize(persona.tenant_id, persona.user_id, persona.account_id)
    with pytest.raises(PermissionError):
        broker.authorize(people[1].tenant_id, people[0].user_id, people[1].account_id)


def test_holdings_and_traits_are_in_range() -> None:
    people, broker = make_population(200, seed=7)
    for persona in people:
        held = broker.positions(persona.account_id)
        assert 1 <= len(held) <= 4
        assert all(p.symbol in QUOTES and p.qty > 0 for p in held)
        assert broker.buying_power(persona.account_id) > 0
        assert 0 <= persona.patience <= 1 and 0 <= persona.attentive <= 1 and 0 <= persona.edits <= 1
        assert persona.style in ("plain", "terse", "typos")
        assert persona.activity > 0
