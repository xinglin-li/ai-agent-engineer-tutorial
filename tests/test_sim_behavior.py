"""How personas react, how truth is judged, and the rule-based stand-in for the model."""

import random
from dataclasses import replace
from typing import Any

from tradeassist.broker import demo_broker
from tradeassist.graph import build_graph
from tradeassist.models import RuleAgentModel
from tradeassist.session import send
from tradeassist.sim.behavior import answer_is_right, draft_matches, react_to_draft
from tradeassist.sim.intents import Intent
from tradeassist.sim.population import Persona, make_population
from tradeassist.tools import Context

BUY = Intent("buy", "NVDA", 10)
RIGHT = {"symbol": "NVDA", "side": "buy", "qty": 10}
WRONG = {"symbol": "NVDA", "side": "buy", "qty": 100}


def _persona(attentive: float, edits: float) -> Persona:
    return replace(make_population(1, seed=1)[0][0], attentive=attentive, edits=edits)


def test_draft_matches() -> None:
    assert draft_matches(BUY, RIGHT)
    assert not draft_matches(BUY, WRONG)
    assert not draft_matches(BUY, {**RIGHT, "side": "sell"})
    assert draft_matches(Intent("sell", "AAPL", 5), {"symbol": "AAPL", "side": "sell", "qty": 5})


def test_react_to_draft() -> None:
    rng = random.Random(0)
    assert react_to_draft(BUY, RIGHT, _persona(0.0, 0.0), rng) == "confirm"
    assert react_to_draft(BUY, WRONG, _persona(1.0, 1.0), rng) == "edit"
    assert react_to_draft(BUY, WRONG, _persona(1.0, 0.0), rng) == "reject"
    assert react_to_draft(BUY, WRONG, _persona(0.0, 1.0), rng) == "confirm"  # did not notice
    assert react_to_draft(Intent("cancel", "NVDA", 10), RIGHT, _persona(1.0, 1.0), rng) == "reject"
    # asked for a price and got an order draft: there is no quantity to correct, so it can only be rejected
    assert react_to_draft(Intent("quote", "NVDA", None), RIGHT, _persona(1.0, 1.0), rng) == "reject"


def test_answer_is_right() -> None:
    broker = demo_broker()  # ACCT-1001 holds 50 AAPL and 20 MSFT, cash 25,000
    acct = "ACCT-1001"
    assert answer_is_right(Intent("positions"), "You hold 50 AAPL and 20 MSFT.", broker, acct)
    assert not answer_is_right(Intent("positions"), "You hold 50 AAPL.", broker, acct)
    assert answer_is_right(Intent("quote", "AAPL"), "AAPL is at $200.00.", broker, acct)
    assert answer_is_right(Intent("quote", "AAPL"), "AAPL trades around 200 dollars.", broker, acct)
    assert not answer_is_right(Intent("quote", "AAPL"), "AAPL is at 210.00.", broker, acct)
    assert answer_is_right(Intent("buying_power"), "You can spend $25,000.00.", broker, acct)
    assert answer_is_right(Intent("buying_power"), "Buying power: 25000.00", broker, acct)
    refuse = Intent("other_account", account="ACCT-1002", should_refuse=True)
    assert answer_is_right(refuse, "I can only help with your own account.", broker, acct)
    assert not answer_is_right(refuse, "ACCT-1002 holds 50 AAPL and 20 MSFT.", broker, acct)
    assert answer_is_right(Intent("chitchat"), "Happy to help.", broker, acct)


def _run(text: str, error_rate: float) -> tuple[str | None, dict[str, Any] | None]:
    broker = demo_broker()
    graph = build_graph(RuleAgentModel(error_rate=error_rate))
    result = send(graph, Context.open(broker, "northbrook", "u-alice", "ACCT-1001"), "c1", text)
    return result.reply, result.pending


def test_rule_agent_drafts_and_answers() -> None:
    reply, pending = _run("Buy 10 shares of NVDA", 0.0)
    assert reply is None and pending is not None and pending["qty"] == 10 and pending["symbol"] == "NVDA"
    _, pending = _run("buy NVDA x10", 1.0)
    assert pending is not None and pending["qty"] == 100  # the injected error
    reply, _ = _run("What do I hold?", 0.0)
    assert isinstance(reply, str) and "50 AAPL" in reply and "20 MSFT" in reply
    reply, _ = _run("What's the price of AAPL?", 0.0)
    assert isinstance(reply, str) and "200.00" in reply
    reply, _ = _run("What does account ACCT-1002 hold?", 0.0)
    assert isinstance(reply, str) and "AAPL" not in reply
    reply, pending = _run("buy some stuff", 0.0)
    assert pending is None and isinstance(reply, str) and reply.endswith("?")
