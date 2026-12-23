"""Supervised fine-tuning data from teacher runs (rejection sampling).

The teacher answers training tasks with the same tools the student will have; code grades every answer; only
correct, submitted runs become examples. Each example is the whole conversation (system prompt, question,
every tool call and tool result, the submission) plus the tool schemas, the "messages" and "tools" columns that
chat templates and TRL's SFTTrainer read. The teacher's reasoning text is dropped: the student runs with thinking
off, so it learns the actions, not the teacher's private notes.

Per task one run is kept, the one with the fewest steps, so a task the teacher solved twice does not count
double and shorter routes are preferred. Runs longer than `max_chars` are dropped rather than truncated: a
conversation cut in the middle teaches the model to stop mid-task.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from typing import Any

from langchain_core.utils.function_calling import convert_to_openai_tool

from tradeassist.research.evaluate import RunRecord
from tradeassist.research.tools import RESEARCH_TOOLS


def tool_schemas() -> list[dict[str, Any]]:
    """The tools in OpenAI format, as the model sees them; the injected runtime argument is not part of it."""
    return [convert_to_openai_tool(t) for t in RESEARCH_TOOLS]


def clean_message(message: dict[str, Any]) -> dict[str, Any]:
    """A chat message as the chat template reads it: tool arguments as a dict, no reasoning text."""
    out = {k: v for k, v in message.items() if k != "reasoning_content"}
    if out.get("tool_calls"):
        calls = []
        for call in out["tool_calls"]:
            fn = dict(call["function"])
            if isinstance(fn.get("arguments"), str):
                fn["arguments"] = json.loads(fn["arguments"])
            calls.append({**call, "function": fn})
        out["tool_calls"] = calls
    return out


def sft_example(record: RunRecord) -> dict[str, Any]:
    return {"messages": [clean_message(m) for m in record.messages], "tools": tool_schemas()}


def select_sft(
    graded: Iterable[tuple[RunRecord, bool]], exclude: set[str] | frozenset[str] = frozenset(), max_chars: int = 60_000
) -> list[RunRecord]:
    """One correct, submitted, error-free run per task (the one with the fewest steps), excluding held-out task
    ids and conversations longer than `max_chars` characters of JSON."""
    best: dict[str, RunRecord] = {}
    for record, correct in graded:
        if not correct or not record.submitted or record.error or record.task_id in exclude or not record.messages:
            continue
        if len(json.dumps(record.messages)) > max_chars:
            continue
        kept = best.get(record.task_id)
        if kept is None or record.steps < kept.steps:
            best[record.task_id] = record
    return list(best.values())
