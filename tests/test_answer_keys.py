"""Answer keys: only values that stand in the reference, and only the ones the question asks for."""

import json
from datetime import date
from pathlib import Path

from langchain_core.messages import AIMessage

from tradeassist.models import ScriptedChatModel
from tradeassist.research.answer_keys import extract_key, load_keys, parse_key, with_answer_keys
from tradeassist.research.datasets import ResearchTask
from tradeassist.research.grade import numeric_match

REFERENCE = """## Answer
The implied run rate is **$24,690 million \u00d7 4 = $98,760 million**, or **$98.76 billion**.
For comparison, fiscal 2024 revenue was **$91.36 billion**."""


def _task(task_id: str, expected: str) -> ResearchTask:
    return ResearchTask(task_id, "nemotron-rl", "What is the implied run rate?", date(2025, 4, 7), expected, "calc")


def test_the_model_picks_and_code_checks() -> None:
    model = ScriptedChatModel(responses=[AIMessage("- **$98.76 billion**")])
    key, reply = extract_key(model, "What is the implied run rate?", REFERENCE)
    assert key == ["$98.76 billion"] and reply == "- **$98.76 billion**"
    answer = "Annualized, revenue would be $98,760 million."
    assert numeric_match(REFERENCE, answer) < 1.0  # the whole reference also asks for two numbers nobody asked for
    assert numeric_match(with_answer_keys([_task("a", REFERENCE)], {"a": key})[0].expected, answer) == 1.0


def test_a_value_the_reference_does_not_contain_is_dropped() -> None:
    assert parse_key("$98.76 billion\n$99.10 billion", REFERENCE) == ["$98.76 billion"]
    assert parse_key("98.76%", REFERENCE) == []  # right digits, wrong unit


def test_none_and_essays_have_no_key() -> None:
    assert parse_key("NONE", REFERENCE) == []
    many = "Values: 1.1%, 2.2%, 3.3%, 4.4%, 5.5%"
    assert parse_key("1.1%\n2.2%\n3.3%\n4.4%\n5.5%", many) == []


def test_numbered_lists_and_signs_survive_parsing() -> None:
    assert parse_key("1. -810bps\n2) 18.2%", "Delta: **-810bps** at 18.2%") == ["-810bps", "18.2%"]
    assert parse_key("-3.72%", "a change of -3.72%") == ["-3.72%"]


def test_tasks_without_a_numeric_result_are_left_out() -> None:
    tasks = [_task("a", REFERENCE), _task("essay", "It was strategic."), _task("xbrl", "Revenue was $5 million.")]
    kept = with_answer_keys(tasks, {"a": ["$98.76 billion"], "essay": []})
    assert [(t.task_id, t.expected) for t in kept] == [("a", "**$98.76 billion**"), ("xbrl", "Revenue was $5 million.")]


def test_keys_are_read_from_the_notebooks_file(tmp_path: Path) -> None:
    assert load_keys(tmp_path / "none.jsonl") == {}
    path = tmp_path / "keys.jsonl"
    path.write_text(json.dumps({"task_id": "a", "values": ["5%"], "reply": "5%"}) + "\n", encoding="utf-8")
    assert load_keys(path) == {"a": ["5%"]}
