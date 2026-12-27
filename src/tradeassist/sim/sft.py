"""Training conversations from the product itself, so a model fine-tuned for another job keeps this one.

The research student learned from conversations in which every assistant turn was a tool call, and forgot how to answer
in words. The cure is to mix in conversations the product already handles well: the untrained model's own sessions,
on simulated days and customers the evaluation never uses, kept only when the simulator says they really succeeded.

Three rules decide what is learned:

- Only the model's own words. After a confirmation, code writes "Order O-0001: bought ..."; a model that learned that
  sentence would start announcing fills it never saw. A conversation is cut before the first reply that code wrote.
- Only sessions that were right after one message, so there is no clarifying question the customer did not deserve.
- Only some wordings. `known_wording` keeps the last phrasing of every request, and all typos, out of the training data,
  so the evaluation can report success on wordings the model has not seen.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from langchain_core.messages import (
    AIMessage,
    AnyMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
    convert_to_openai_messages,
)
from langchain_core.utils.function_calling import convert_to_openai_tool

from tradeassist.graph import BY_CODE, TradeGraph
from tradeassist.instructions import SYSTEM_PROMPT
from tradeassist.research.sft import clean_message
from tradeassist.session import thread_key
from tradeassist.sim.intents import Intent
from tradeassist.sim.phrasing import PLAIN, TERSE, fill
from tradeassist.sim.population import Persona
from tradeassist.sim.runner import SessionRecord
from tradeassist.tools import ALL_TOOLS


def known_wording(text: str, intent: Intent, wordings: int = 3) -> bool:
    """The message is one of the first `wordings` phrasings of this request, letter for letter."""
    return any(text == fill(t, intent) for register in (PLAIN, TERSE) for t in register[intent.kind][:wordings])


def conversation(graph: TradeGraph, persona: Persona, record: SessionRecord) -> list[AnyMessage]:
    """The session's messages as the graph stored them, tool calls and tool results included."""
    key = thread_key(persona, record.session_id)
    messages: list[AnyMessage] = graph.get_state({"configurable": {"thread_id": key}}).values["messages"]
    return messages


def product_example(messages: Sequence[AnyMessage]) -> dict[str, Any] | None:
    """The conversation up to the first reply that code wrote, or None when it is not one request handled at once.

    Code speaks after a draft (confirmed or rejected) and when a turn hits the step limit. Only the first is a finished
    piece of work, so a cut conversation has to end with a draft."""
    own: list[AnyMessage] = []
    for m in messages:
        if isinstance(m, AIMessage) and m.response_metadata.get("written_by") == BY_CODE["written_by"]:
            break
        own.append(m)
    cut = len(messages) - len(own)
    if cut > 1 or sum(isinstance(m, HumanMessage) for m in own) != 1:
        return None
    if cut and not (isinstance(own[-1], ToolMessage) and own[-1].name == "draft_order"):
        return None
    chat = convert_to_openai_messages([SystemMessage(SYSTEM_PROMPT), *own])
    assert isinstance(chat, list)
    return {"messages": [clean_message(m) for m in chat], "tools": [convert_to_openai_tool(t) for t in ALL_TOOLS]}


def select_product(
    graph: TradeGraph, people: Sequence[Persona], records: Sequence[SessionRecord], wordings: int = 3
) -> list[tuple[str, dict[str, Any]]]:
    """(session id, example) for every session that truly succeeded after one message in a known wording."""
    by_user = {(p.tenant_id, p.user_id): p for p in people}
    chosen = []
    for r in records:
        if not r.true_success or r.error or not known_wording(r.turns[0]["text"], Intent(**r.intent), wordings):
            continue
        example = product_example(conversation(graph, by_user[r.tenant_id, r.user_id], r))
        if example is not None:
            chosen.append((r.session_id, example))
    return chosen
