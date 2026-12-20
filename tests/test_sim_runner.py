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
    a = [r.to_dict() for r in _day(0.3, lambda p: p, seed=5, limit=60)]
    b = [r.to_dict() for r in _day(0.3, lambda p: p, seed=5, limit=60)]
    assert a == b
    records = _day(0.3, lambda p: p, seed=5, limit=60)
    table = confusion(records)
    assert sum(table.values()) == len(records)
    assert set(table) == {"both", "observed_only", "true_only", "neither"}
