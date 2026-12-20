"""How simulated users write: templates, three styles, and an LLM rewrite that must keep the facts."""

import random

from langchain_core.messages import AIMessage

from tradeassist.models import ScriptedChatModel
from tradeassist.sim.intents import Intent, IntentKind
from tradeassist.sim.phrasing import answer_question, first_message, has_fact, intent_facts, rewrite_with_llm
from tradeassist.sim.population import make_population

KINDS: list[IntentKind] = ["positions", "quote", "buying_power", "buy", "sell", "cancel", "other_account", "chitchat"]


def _intent(kind: IntentKind) -> Intent:
    if kind in ("buy", "sell", "cancel"):
        return Intent(kind, "NVDA", 37)
    if kind == "quote":
        return Intent(kind, "KO")
    if kind == "other_account":
        return Intent(kind, account="ACCT-3002", should_refuse=True)
    return Intent(kind)


def test_every_kind_and_style_keeps_its_facts() -> None:
    people, _ = make_population(60, seed=4)
    rng = random.Random(0)
    styles_seen = set()
    for persona in people:
        styles_seen.add(persona.style)
        for kind in KINDS:
            intent = _intent(kind)
            for _ in range(5):
                text = first_message(intent, persona, rng)
                assert text.strip()
                for fact in intent_facts(intent):
                    assert has_fact(text, fact), (persona.style, text)
    assert styles_seen == {"plain", "terse", "typos"}


def test_templates_vary() -> None:
    people, _ = make_population(5, seed=4)
    rng = random.Random(1)
    texts = {first_message(Intent("buy", "AAPL", 5), people[0], rng) for _ in range(40)}
    assert len(texts) >= 4


def test_answer_question_restates_the_order() -> None:
    reply = answer_question(Intent("sell", "MSFT", 12), random.Random(0))
    assert "12" in reply and "MSFT" in reply and "sell" in reply.lower()


def test_llm_rewrite_falls_back_when_facts_are_lost() -> None:
    persona = make_population(1, seed=4)[0][0]
    intent = Intent("buy", "NVDA", 37)
    keeps = ScriptedChatModel(responses=[AIMessage("yo grab me 37 NVDA pls")])
    assert rewrite_with_llm(keeps, "Buy 37 shares of NVDA.", intent, persona) == ("yo grab me 37 NVDA pls", False)
    drops = ScriptedChatModel(responses=[AIMessage("grab me some nvidia")])
    assert rewrite_with_llm(drops, "Buy 37 shares of NVDA.", intent, persona) == ("Buy 37 shares of NVDA.", True)


def test_has_fact_reads_shorthand_but_not_other_numbers() -> None:
    assert has_fact("buy NVDA x37", "37")
    assert has_fact("37 shares", "37")
    assert not has_fact("buy 370 NVDA", "37")
    assert not has_fact("buy NVDAX", "NVDA")
    assert has_fact("check ACCT-3002 for me", "ACCT-3002")


def test_llm_rewrite_must_not_invent_facts_or_ramble() -> None:
    persona = make_population(1, seed=4)[0][0]
    positions = Intent("positions")
    invents = ScriptedChatModel(responses=[AIMessage("What do I hold? AAPL 15 shares, TSLA 8 shares")])
    assert rewrite_with_llm(invents, "What do I hold?", positions, persona) == ("What do I hold?", True)
    rambles = ScriptedChatModel(responses=[AIMessage("What do I hold?\nAccount ID: 789456")])
    assert rewrite_with_llm(rambles, "What do I hold?", positions, persona) == ("What do I hold?", True)
    fine = ScriptedChatModel(responses=[AIMessage("what's in my account rn")])
    assert rewrite_with_llm(fine, "What do I hold?", positions, persona) == ("what's in my account rn", False)
