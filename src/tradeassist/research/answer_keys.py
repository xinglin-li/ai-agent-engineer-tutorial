"""Answer keys: the values a reference answer gives as its result, without everything else it mentions.

NVIDIA's reference answers are explanations. They bold inputs, context and a second way to write the result, and a grader
that asks for every bolded number fails an answer that is right: asked for a difference between two salaries, "$200,000"
was marked wrong because the reference also mentioned other pay. A judge model reads each question with its reference
once and copies out the final values; code then grades every answer against those values, the same way each time.

The model only selects. A value it returns must stand in the reference, so it cannot make up a key. A question whose
answer is not a number (an explanation, a yes or no) gets no key: code cannot grade it, and it is left out of training
data and rewards.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import replace
from pathlib import Path

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage

from tradeassist.research.datasets import ResearchTask
from tradeassist.research.grade import extract_numbers

KEY_PROMPT = """You prepare the answer key for a financial question that will be graded by code.
Question: {question}

Reference answer:
{reference}

List the final value or values the question asks for, one per line, copied exactly as the reference writes them, with
their sign, currency, scale word and unit. Leave out inputs, intermediate results, targets already given in the question,
dates, page numbers, and a second way to write the same value. If the question asks for an explanation, or its answer is
only yes or no, reply NONE. Reply with the values or NONE, nothing else."""
MAX_VALUES = (
    4  # a question with more "final" values is an essay; requiring all of them would bring the old problem back
)


def parse_key(reply: str, reference: str) -> list[str]:
    """The values in the reply whose numbers stand in the reference; empty for NONE, or when there are too many."""
    known = {(round(abs(n.value), 6), n.unit) for n in extract_numbers(reference.replace("**", ""))}
    values: list[str] = []
    for line in reply.splitlines():
        text = re.sub(r"^\s*(?:[-*\u2022]|\d+[.)])\s+", "", line).replace("**", "").strip()
        numbers = extract_numbers(text)
        if numbers and all((round(abs(n.value), 6), n.unit) in known for n in numbers) and text not in values:
            values.append(text)
    return values if len(values) <= MAX_VALUES else []


def extract_key(model: BaseChatModel, question: str, reference: str) -> tuple[list[str], str]:
    reply = str(model.invoke([HumanMessage(KEY_PROMPT.format(question=question, reference=reference))]).content)
    return parse_key(reply, reference), reply


def load_keys(path: Path) -> dict[str, list[str]]:
    """Task id to key values, from the file notebook 14 writes; empty when it has not been run."""
    if not path.exists():
        return {}
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return {row["task_id"]: list(row["values"]) for row in rows}


def with_answer_keys(tasks: Iterable[ResearchTask], keys: Mapping[str, Sequence[str]]) -> list[ResearchTask]:
    """The tasks with their key as the reference. A task whose key is empty is dropped; one without a key entry (the
    XBRL questions, whose references are short and written by code) stays as it is."""
    out = []
    for task in tasks:
        if task.task_id not in keys:
            out.append(task)
        elif keys[task.task_id]:
            out.append(replace(task, expected="; ".join(f"**{v}**" for v in keys[task.task_id])))
    return out
