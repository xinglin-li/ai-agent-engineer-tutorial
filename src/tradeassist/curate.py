"""From a production log to data that one can test with and learn from.

Every function answers one question about a line of the log (see sim/visits.py for its form): can it be read, what has to come out
of it, is it the same as another one, what does the customer's edit mean, and what may a model learn from it. None of them looks at
anything that a real log would not contain.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from collections.abc import Iterable, Sequence
from typing import Any, Literal

from tradeassist.words import DETAILS, STOCK, asked_for, check_draft

Line = dict[str, Any]
NEEDED = ("trace_id", "time", "user_id", "version", "state", "messages", "events", "latency_ms")


# ---- Reading ---------------------------------------------------------------------------------------------------------


def _wrong_with(line: Line) -> str | None:
    for name in NEEDED:
        if line.get(name) is None:
            return f"{name} is missing"
    if line["latency_ms"] < 0:
        return "latency below zero"
    if not line["messages"] or line["messages"][0].get("role") != "user":
        return "does not begin with the customer"
    return None


def read_export(text: str) -> tuple[list[Line], dict[str, int]]:
    """The lines that can be used, and how many were thrown out for which reason."""
    lines: list[Line] = []
    thrown_out: Counter[str] = Counter()
    seen: set[str] = set()
    for raw in text.splitlines():
        if not raw.strip():
            continue
        try:
            line = json.loads(raw)
        except json.JSONDecodeError:
            thrown_out["not JSON"] += 1
            continue
        if reason := _wrong_with(line):
            thrown_out[reason] += 1
        elif line["trace_id"] in seen:
            thrown_out["exported twice"] += 1
        else:
            seen.add(line["trace_id"])
            lines.append(line)
    return lines, dict(thrown_out)


# ---- What has to come out --------------------------------------------------------------------------------------------

EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b(?<!\.)")
PHONE = re.compile(r"\b\d{3}-\d{3}-\d{4}\b")
ACCOUNT = re.compile(r"\b\d{4}-\d{4}-\d{4}\b")
PERSON = r"[A-Z][a-z]+ [A-Z][a-z]+"
NAME = re.compile(rf"(?<=This is )({PERSON})(?=[.,!]|$)|(?<=My name is )({PERSON})\b|\b({PERSON})(?= here\b)")


def redact(text: str) -> str:
    """The text without e-mail addresses, phone numbers, account numbers and names. Rules find names only behind the words that
    usually announce them, so some will slip through; how many is something to measure."""
    for pattern, sign in ((EMAIL, "<EMAIL>"), (PHONE, "<PHONE>"), (ACCOUNT, "<ACCOUNT>"), (NAME, "<NAME>")):
        text = pattern.sub(sign, text)
    return text


def redact_line(line: Line) -> Line:
    return {
        **line,
        "messages": [{**m, "content": redact(m["content"])} if m["role"] == "user" else m for m in line["messages"]],
    }


# ---- The same or not the same ----------------------------------------------------------------------------------------


def shape(text: str) -> str:
    """The sentence without its numbers, its stocks and its small differences: "sell N shares of S"."""
    said = DETAILS.sub(" ", redact(text)).lower()
    for name in STOCK.values():
        said = name.sub(" S ", said)
    said = re.sub(r"\$?\d[\d,.]*%?", " N ", said)
    return " ".join(re.sub(r"[^\w\s]", " ", said).split())


def _pieces(text: str) -> set[str]:
    return {text[i : i + 4] for i in range(max(1, len(text) - 3))}


def overlap(a: str, b: str) -> float:
    """The share of four-letter pieces that two sentences have in common, from 0 to 1 (Jaccard similarity)."""
    x, y = _pieces(a), _pieces(b)
    return len(x & y) / len(x | y)


def without_overlap(texts: Iterable[str], exam: Iterable[str], at: float = 0.7) -> list[str]:
    """The texts that are not nearly the same as a question of the exam. A stock or a number makes no difference."""
    questions = [_pieces(q) for q in {shape(q) for q in exam}]

    def near(text: str) -> bool:
        own = _pieces(shape(text))
        return any(len(own & q) >= at * len(own | q) for q in questions)

    return [text for text in texts if not near(text)]


# ---- What an edit means ----------------------------------------------------------------------------------------------


def _ticket(answer: str) -> dict[str, Any] | None:
    """The draft in a tool's answer, or None when the tool refused."""
    try:
        found = json.loads(answer.split("\n")[0])
    except json.JSONDecodeError:
        return None
    return {k: found[k] for k in ("symbol", "side", "qty")} if isinstance(found, dict) and "qty" in found else None


def drafts(line: Line) -> list[tuple[int, dict[str, Any]]]:
    """Every draft of the visit: (place of the model's call in the conversation, {symbol, side, qty}).

    The numbers come from the tool's answer. Since version 2 the model only passes on "half", and code works out how many that is.
    A log without the answers still has what the model passed, which in version 1 is the same."""
    out = []
    messages = line["messages"]
    for n, m in enumerate(messages):
        if not any(call["name"] == "draft_order" for call in m.get("tool_calls", [])):
            continue
        answers = [x for x in messages[n + 1 : n + 1 + len(m["tool_calls"])] if x.get("name") == "draft_order"]
        for call, answer in zip(
            [c for c in m["tool_calls"] if c["name"] == "draft_order"], answers or [None], strict=False
        ):
            args = call["args"]
            ticket = _ticket(answer["content"]) if answer else None
            if (
                ticket is None
                and {"symbol", "side", "qty"} <= args.keys()
                and not (answer and "Error" in answer["content"][:20])
            ):
                ticket = _plain({k: args[k] for k in ("symbol", "side", "qty")})
            if ticket:
                out.append((n, ticket))
    return out


def edit_kind(line: Line) -> Literal["correction", "change of mind", "cannot tell"] | None:
    """The customer changed a draft. Was it wrong, or do they want something else now? The words of the first message decide."""
    found = drafts(line)
    if "edited" not in line["events"] or not found:
        return None
    verdict = check_draft(line["messages"][0]["content"], _plain(found[0][1]), line["state"])
    return {"does not fit": "correction", "fits": "change of mind", "cannot tell": "cannot tell"}[verdict]  # type: ignore[return-value]


def _plain(args: dict[str, Any]) -> dict[str, Any]:
    return {**args, "symbol": str(args["symbol"]).upper()}


# ---- What a model may learn ------------------------------------------------------------------------------------------


def chat(messages: Sequence[dict[str, Any]], prompt: str) -> list[dict[str, Any]]:
    """The messages in the form that chat templates read."""
    out: list[dict[str, Any]] = [{"role": "system", "content": prompt}]
    for m in messages:
        entry = {"role": m["role"], "content": m["content"]}
        if m.get("tool_calls"):
            entry["tool_calls"] = [
                {"type": "function", "function": {"name": c["name"], "arguments": c["args"]}} for c in m["tool_calls"]
            ]
        if m["role"] == "tool":
            entry["name"] = m["name"]
        out.append(entry)
    return out


def first_attempt(line: Line) -> dict[str, Any]:
    """The first draft, or else the first answer in words, in the form of a replay: what the assistant made of the first message
    alone. A draft that came only after the customer had written again does not count."""
    turn = [line["messages"][0]]
    for m in line["messages"][1:]:
        if m["role"] == "user" or m.get("by") == "code":
            break
        turn.append(m)
    found = drafts({"messages": turn})
    said = [m["content"] for m in turn[1:] if m["role"] == "assistant" and m["content"] and not m.get("tool_calls")]
    return {"draft": found[0][1] if found else None, "reply": said[-1] if said else ""}


def _own_part(line: Line) -> list[dict[str, Any]] | None:
    """What the model did about the customer's first message, up to the first words that code wrote.

    Code writes "Order O-0001: sold ...". A model that learned such a sentence would announce sales that never took place."""
    own: list[dict[str, Any]] = []
    for m in line["messages"]:
        if m.get("by") == "code" or (own and m["role"] == "user"):
            break
        own.append(m)
    while own and own[-1]["role"] == "tool":  # the result of the last step is not something the model has written
        own.pop()
    return own if own[-1]["role"] == "assistant" else None


def tools_and_prompt(prompt: str | None, tools: Sequence[Any] | None) -> tuple[str, list[dict[str, Any]]]:
    from langchain_core.utils.function_calling import convert_to_openai_tool

    from tradeassist.instructions import SYSTEM_PROMPT
    from tradeassist.tools import ALL_TOOLS

    return prompt or SYSTEM_PROMPT, [convert_to_openai_tool(t) for t in tools or ALL_TOOLS]


def first_turn_row(line: Line, prompt: str | None = None, tools: Sequence[Any] | None = None) -> dict[str, Any] | None:
    """The model's first attempt as a training example, right or wrong: what one learns from a log that nobody has looked at."""
    own = _own_part(line)
    if own is None:
        return None
    said, schemas = tools_and_prompt(prompt, tools)
    return {"trace_id": line["trace_id"], "messages": chat(own, said), "tools": schemas}


def golden_row(line: Line, prompt: str | None = None, tools: Sequence[Any] | None = None) -> dict[str, Any] | None:
    """The visit as a training example, or None when the customer had to write a second time or was not happy."""
    once = sum(m["role"] == "user" for m in line["messages"]) == 1
    return first_turn_row(line, prompt, tools) if once and line["events"] in ([], ["confirmed"], ["rejected"]) else None


def _right_and_wrong(line: Line) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any]] | None:
    """(what came before, the right arguments, the wrong ones) for a corrected draft, if the right number could be known."""
    found = drafts(line)
    if edit_kind(line) != "correction" or len(found) < 2 or "confirmed" not in line["events"]:
        return None
    (at, wrong), (_, right) = found[0], found[-1]
    first = line["messages"][0]["content"]
    if check_draft(first, _plain(right), line["state"]) != "fits":
        return None
    before = line["messages"][:at]
    ask = asked_for(first)
    assert ask is not None  # otherwise the draft could not have been compared
    needed = None if ask.shares is not None else "get_quote" if ask.dollars is not None else "get_positions"
    if needed and needed not in {m["name"] for m in before if m["role"] == "tool"}:
        return None  # the model had not looked; the right number would have been a guess, and guessing is what it would learn
    return before, right, wrong


def _call(args: dict[str, Any]) -> dict[str, Any]:
    return {
        "role": "assistant",
        "content": "",
        "tool_calls": [{"type": "function", "function": {"name": "draft_order", "arguments": args}}],
    }


def repaired_row(line: Line, prompt: str | None = None, tools: Sequence[Any] | None = None) -> dict[str, Any] | None:
    """A corrected visit as it should have gone: the same steps, and the number that the customer had meant.

    For version 1 of the tools, where the model passes a number of shares."""
    found = _right_and_wrong(line)
    if found is None:
        return None
    before, right, _ = found
    said, schemas = tools_and_prompt(prompt, tools)
    return {"trace_id": line["trace_id"], "messages": [*chat(before, said), _call(right)], "tools": schemas}


def preference_pair(line: Line, prompt: str | None = None, tools: Sequence[Any] | None = None) -> dict[str, Any] | None:
    """The same conversation with a better and a worse last step, for training by comparison (DPO)."""
    found = _right_and_wrong(line)
    if found is None:
        return None
    before, right, wrong = found
    said, schemas = tools_and_prompt(prompt, tools)
    return {
        "trace_id": line["trace_id"],
        "prompt": chat(before, said),
        "chosen": _call(right),
        "rejected": _call(wrong),
        "tools": schemas,
    }
