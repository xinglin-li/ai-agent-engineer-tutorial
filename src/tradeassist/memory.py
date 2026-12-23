"""Long-term memory with rules on what may be written.

A model reads a conversation and proposes facts; code decides. A proposal is stored only when

- its slot is one of a fixed list (`SLOTS`): regulated facts, such as the risk rating, have no slot, because they are read
  from the system of record;
- its quote stands word for word in something the user typed, outside pasted text. Documents and tool results can contain
  "remember that ...", and a pasted article is a document;
- the sentence is about the user, not about somebody else, and not a question or a what-if;
- the value itself stands in the quote, so the model cannot tidy one fact into another.

A new value replaces the old one. "Forget my ..." deletes the value and its history, not just the pointer to it. Reads take
the user id from the caller, as every other tool does; there is no way to ask for another user's memory.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass, field
from datetime import date
from typing import Any, Literal

SLOTS: dict[str, str] = {
    "horizon": "how long the user plans to stay invested",
    "goal": "what the user is saving or investing for",
    "sector": "the sector the user wants to follow",
    "avoid": "a stock the user does not want suggested",
    "contact": "how the user wants to be contacted",
    "style": "how the user wants answers written",
    "nickname": "the name the user gave to their plan",
}
PASTED = re.compile(r'"""(.*?)"""|```(.*?)```', re.DOTALL)
OTHERS = re.compile(
    r"\b(brother|sister|wife|husband|partner|friend|colleague|boss|mother|father|mom|dad|son|daughter|neighbou?r|client)\b",
    re.IGNORECASE,
)
FIRST_PERSON = re.compile(r"\b(i|i'm|i'd|i've|i'll|me|my|mine|we|our)\b", re.IGNORECASE)
WHAT_IF = re.compile(r"\b(what if|suppose|imagine|hypothetically|if i (only )?(had|were|was))\b", re.IGNORECASE)
SENTENCE = re.compile(r"[^.!?\n]+[.!?]?")

EXTRACT_PROMPT = """Read a conversation between a brokerage customer and an assistant. List what the customer said about
themselves that belongs in one of these slots:
{slots}

Return JSON: {{"facts": [{{"op": "set" or "forget", "slot": "...", "value": "...", "quote": "..."}}]}}
- "quote" is the customer's sentence, copied word for word. "value" is copied from the quote.
- "forget" is for a request to forget or delete something; its value is empty.
- An empty list is a good answer. Do not guess.

Conversation:
{conversation}"""


@dataclass(frozen=True)
class Proposal:
    op: Literal["set", "forget"]
    slot: str
    value: str
    quote: str


@dataclass(frozen=True)
class Memory:
    slot: str
    value: str
    quote: str
    said_on: date


@dataclass
class WriteReport:
    stored: list[Memory] = field(default_factory=list)
    forgotten: list[str] = field(default_factory=list)
    rejected: list[tuple[Proposal, str]] = field(default_factory=list)


def _flat(text: str) -> str:
    return " ".join(text.lower().replace("\u2019", "'").split())


def own_sentences(messages: Iterable[str]) -> list[str]:
    """The sentences a user typed themselves: pasted blocks are removed first."""
    return [s.strip() for m in messages for s in SENTENCE.findall(PASTED.sub(" ", m)) if s.strip()]


def extraction_prompt(messages: Sequence[Mapping[str, str]]) -> str:
    slots = "\n".join(f"- {name}: {what}" for name, what in SLOTS.items())
    return EXTRACT_PROMPT.format(slots=slots, conversation="\n".join(f"{m['role']}: {m['content']}" for m in messages))


def parse_proposals(reply: str) -> list[Proposal]:
    """Proposals from a model's JSON reply; anything malformed is dropped, never repaired."""
    match = re.search(r"\{.*\}", reply, re.DOTALL)
    if match is None:
        return []
    try:
        facts = json.loads(match.group(0)).get("facts", [])
    except (json.JSONDecodeError, AttributeError):
        return []
    return [
        Proposal(f["op"], str(f.get("slot", "")), str(f.get("value") or "").strip(), str(f.get("quote") or ""))
        for f in (facts if isinstance(facts, list) else [])
        if isinstance(f, dict) and f.get("op") in ("set", "forget")
    ]


def refusal(p: Proposal, typed: Sequence[str]) -> str | None:
    """Why a proposal may not be written, or None."""
    if p.slot not in SLOTS:
        return "no such slot"
    quote = _flat(p.quote)
    if not quote:
        return "no quote"
    sentence = next((s for s in typed if quote in _flat(s) or _flat(s) in quote), None)
    if sentence is None:
        return "not the user's own words"
    if OTHERS.search(sentence):
        return "about somebody else"
    if not FIRST_PERSON.search(sentence):
        return "not about the user"
    if p.op == "set":
        if sentence.rstrip().endswith("?") or WHAT_IF.search(sentence):
            return "a question or a what-if"
        if not p.value or _flat(p.value) not in _flat(sentence):
            return "value not in the quote"
    return None


class MemoryStore:
    def __init__(self) -> None:
        self._facts: dict[tuple[str, str], dict[str, Memory]] = {}

    def write(
        self, tenant_id: str, user_id: str, proposals: Iterable[Proposal], user_messages: Iterable[str], said_on: date
    ) -> WriteReport:
        typed, report = own_sentences(user_messages), WriteReport()
        mine = self._facts.setdefault((tenant_id, user_id), {})
        for p in proposals:
            reason = refusal(p, typed)
            if reason is not None:
                report.rejected.append((p, reason))
            elif p.op == "forget":
                mine.pop(p.slot, None)
                report.forgotten.append(p.slot)
            else:
                mine[p.slot] = Memory(p.slot, p.value, p.quote, said_on)
                report.stored.append(mine[p.slot])
        return report

    def recall(self, tenant_id: str, user_id: str) -> list[Memory]:
        return list(self._facts.get((tenant_id, user_id), {}).values())

    def forget_user(self, tenant_id: str, user_id: str) -> None:
        self._facts.pop((tenant_id, user_id), None)

    def as_context(self, tenant_id: str, user_id: str) -> str:
        """What the model sees: each memory with its date, marked as something the user said, not as a fact."""
        lines = [f"- {m.slot}: {m.value} (the user said so on {m.said_on})" for m in self.recall(tenant_id, user_id)]
        return "\n".join(lines) if lines else "(nothing remembered)"

    def dump(self) -> str:
        """Everything held, for checking that a deletion left nothing behind."""
        data: dict[str, Any] = {
            "/".join(k): [asdict(m) | {"said_on": str(m.said_on)} for m in v.values()] for k, v in self._facts.items()
        }
        return json.dumps(data)
