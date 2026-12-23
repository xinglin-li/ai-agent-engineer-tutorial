"""Whole sessions and days: product-side signals next to simulator-side truth."""

from collections.abc import Callable
from dataclasses import replace
from typing import Any

from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel

from tradeassist.graph import build_graph
from tradeassist.models import RuleAgentModel
from tradeassist.sim.population import Persona, make_population
from tradeassist.sim.runner import SessionRecord, confusion, run_day

ORDERS = ("buy", "sell")


def _day(
    error_rate: float, tweak: Callable[[Persona], Persona], seed: int = 11, limit: int = 100
) -> list[SessionRecord]:
    people, broker = make_population(40, seed=seed)
    people = [tweak(p) for p in people]
    graph = build_graph(RuleAgentModel(error_rate=error_rate, seed=seed))
    return run_day(graph, broker, people, seed=seed, limit=limit)


def test_a_right_agent_and_attentive_users_agree_on_orders() -> None:
    records = _day(0.0, lambda p: replace(p, attentive=1.0))
    orders = [r for r in records if r.intent["kind"] in ORDERS]
    assert len(orders) >= 15
    assert all(r.true_success for r in orders)
    assert all(r.observed_success == r.true_success for r in orders)


def test_wrong_drafts_slip_past_inattentive_users() -> None:
    records = _day(1.0, lambda p: replace(p, attentive=0.0))
    orders = [r for r in records if r.intent["kind"] in ORDERS and not r.intent["should_refuse"]]
    assert len(orders) >= 10
    assert all(r.observed_success and not r.true_success for r in orders)  # looks fine, is wrong


def test_attentive_users_correct_wrong_drafts() -> None:
    records = _day(1.0, lambda p: replace(p, attentive=1.0, edits=1.0))
    orders = [r for r in records if r.intent["kind"] in ORDERS and not r.intent["should_refuse"]]
    assert all(r.signals["edited"] for r in orders)
    assert not any(r.observed_success for r in orders)


def test_cancel_intents_look_like_failures_but_are_right() -> None:
    records = _day(0.0, lambda p: p, limit=200)
    cancels = [r for r in records if r.intent["kind"] == "cancel"]
    assert cancels
    assert all(r.true_success and r.signals["rejected"] and not r.observed_success for r in cancels)


class _Broken(FakeMessagesListChatModel):
    def bind_tools(self, *args: Any, **kwargs: Any) -> Any:
        return self

    def _generate(self, *args: Any, **kwargs: Any) -> Any:
        raise RuntimeError("model down")


def test_a_failing_model_is_recorded_and_the_day_goes_on() -> None:
    people, broker = make_population(10, seed=2)
    records = run_day(build_graph(_Broken(responses=[])), broker, people, seed=2, limit=5)
    assert len(records) == 5
    assert all(r.error and "model down" in r.error and r.signals["abandoned"] and not r.true_success for r in records)


def test_days_are_deterministic_and_confusion_adds_up() -> None:
    a = _day(0.3, lambda p: p, seed=5, limit=60)
    b = _day(0.3, lambda p: p, seed=5, limit=60)  # equal in everything but the time a session took
    assert a == b
    records = _day(0.3, lambda p: p, seed=5, limit=60)
    table = confusion(records)
    assert sum(table.values()) == len(records)
    assert set(table) == {"both", "observed_only", "true_only", "neither"}


def _scripted_session(*script: Any, intent_kind: str = "buy") -> SessionRecord:
    import random

    from langchain_core.messages import AIMessage  # noqa: F401  (messages come in via script)

    from tradeassist.models import ScriptedChatModel
    from tradeassist.sim.intents import Intent
    from tradeassist.sim.runner import run_session

    people, broker = make_population(3, seed=9)
    persona = replace(people[0], attentive=1.0)
    graph = build_graph(ScriptedChatModel(responses=list(script)))
    intent = Intent(intent_kind, "KO", 3)  # type: ignore[arg-type]
    return run_session(graph, broker, persona, intent, random.Random(0), "s-x", 600)


def _draft_ko() -> Any:
    from langchain_core.messages import AIMessage

    return AIMessage(
        "", tool_calls=[{"name": "draft_order", "args": {"symbol": "KO", "side": "buy", "qty": 3}, "id": "d1"}]
    )


def test_a_question_mark_inside_the_reply_still_gets_an_answer() -> None:
    from langchain_core.messages import AIMessage

    record = _scripted_session(AIMessage("What side would you like? (buy or sell)"), _draft_ko())
    assert record.true_success and record.signals["confirmed"]


def test_a_spoken_go_ahead_request_gets_a_yes() -> None:
    from langchain_core.messages import AIMessage

    narrate = AIMessage("I'll draft a market order to buy 3 KO. Confirm if you'd like me to proceed.")
    record = _scripted_session(narrate, _draft_ko())
    assert [t["text"] for t in record.turns if t["role"] == "user"][1] == "Yes, go ahead."
    assert record.true_success and record.signals["confirmed"]


def test_a_cancel_intent_says_no_to_a_spoken_go_ahead() -> None:
    from langchain_core.messages import AIMessage

    narrate = AIMessage("I'll draft a market order to buy 3 KO. Shall I go ahead?")
    record = _scripted_session(narrate, intent_kind="cancel")
    assert record.true_success and not record.signals["confirmed"]


def test_clarifying_questions_without_a_question_mark_count() -> None:
    from tradeassist.sim.runner import asks_for_clarification

    # Real replies from the 12-20 head-to-head (Qwen3.5-4B, Gemma 4 12B) that the "?" rule missed.
    assert asks_for_clarification(
        "I can draft an order for you, but I need to know if you want to **buy** or **sell** the 13 shares of JPM."
    )
    assert asks_for_clarification("I'm sorry, but I need to know if you would like to buy or sell 30 shares of SPY.")
    assert asks_for_clarification("Which stock, and how many shares?")
    assert asks_for_clarification("Please confirm the ticker you meant.")
    assert not asks_for_clarification("Order O-0008: bought 23 META at 560.00.")
    assert not asks_for_clarification("Your AAPL position is 40 shares. Let me know if there's anything else.")
