"""Product sessions become training conversations: only what the model wrote, only sessions it got right at once."""

import json
import random
from typing import Any

from langchain_core.messages import AIMessage, BaseMessage

from tradeassist.graph import SYSTEM_PROMPT, build_graph
from tradeassist.models import RuleAgentModel, ScriptedChatModel
from tradeassist.sim.intents import Intent
from tradeassist.sim.population import make_population
from tradeassist.sim.runner import run_day, run_session
from tradeassist.sim.sft import conversation, known_wording, product_example, select_product


def test_known_wording_keeps_some_phrasings_for_the_test() -> None:
    quote, buy = Intent("quote", "NVDA"), Intent("buy", "NVDA", 7)
    assert known_wording("What's the price of NVDA?", quote) and known_wording("quote NVDA", quote)
    assert not known_wording("Where is NVDA right now?", quote) and not known_wording(
        "px NVDA", quote
    )  # the fourth ones
    assert not known_wording("Buy 7 shares fo NVDA.", buy)  # two letters swapped
    assert known_wording("Where is NVDA right now?", quote, wordings=4)


def _day(model: Any, seed: int = 5, n: int = 60) -> tuple[Any, Any, Any]:
    people, broker = make_population(40, seed=seed)
    graph = build_graph(model)
    return graph, people, run_day(graph, broker, people, seed=seed, limit=n)


def test_select_product_learns_no_sentence_that_code_wrote() -> None:
    graph, people, records = _day(RuleAgentModel(error_rate=0.2, seed=1))
    chosen = select_product(graph, people, records, wordings=4)
    assert 10 < len(chosen) < len(records)
    by_id = {r.session_id: r for r in records}
    kinds = set()
    for session_id, example in chosen:
        record, messages = by_id[session_id], example["messages"]
        assert record.true_success and record.error is None
        kinds.add(record.intent["kind"])
        assert messages[0] == {"role": "system", "content": SYSTEM_PROMPT}
        assert [m["role"] for m in messages].count("user") == 1
        text = " ".join(str(m["content"]) for m in messages if m["role"] == "assistant")
        assert "Order O-" not in text and "Order not placed" not in text and "cancelled" not in text
        for m in messages:
            for call in m.get("tool_calls", []):
                assert isinstance(call["function"]["arguments"], dict)  # what the chat template reads
        assert {t["function"]["name"] for t in example["tools"]} >= {"draft_order", "get_positions"}
        assert "runtime" not in json.dumps(example["tools"])
    assert {"buy", "sell", "positions", "quote"} <= kinds


def test_an_order_ends_with_the_draft_and_a_question_with_words() -> None:
    graph, people, records = _day(RuleAgentModel(seed=1))
    last: dict[str, dict[str, Any]] = {}
    for session_id, example in select_product(graph, people, records, wordings=4):
        kind = next(r.intent["kind"] for r in records if r.session_id == session_id)
        last.setdefault(kind, example["messages"][-1])
    assert last["buy"]["role"] == "tool" and last["buy"]["name"] == "draft_order"
    assert last["positions"]["role"] == "assistant" and last["positions"]["content"].startswith("You hold")


def test_a_second_user_message_or_a_stuck_turn_is_not_an_example() -> None:
    people, broker = make_population(5, seed=3)
    person = people[0]
    asks = ScriptedChatModel(responses=[AIMessage("Which stock?"), AIMessage("I can't do that.")])
    graph = build_graph(asks)
    record = run_session(graph, broker, person, Intent("buy", "NVDA", 1), random.Random(0), "s1", 600)
    assert product_example(conversation(graph, person, record)) is None
    loop: list[BaseMessage] = [
        AIMessage("", tool_calls=[{"name": "get_positions", "args": {}, "id": f"c{i}"}]) for i in range(12)
    ]
    graph = build_graph(ScriptedChatModel(responses=loop))
    record = run_session(graph, broker, person, Intent("positions"), random.Random(0), "s2", 600, max_turns=1)
    assert "could not finish" in record.turns[1]["text"]
    assert product_example(conversation(graph, person, record)) is None
