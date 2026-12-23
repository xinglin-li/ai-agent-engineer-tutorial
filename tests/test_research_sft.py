"""Teacher runs become supervised fine-tuning examples: whole conversations in chat format, tools included."""

import json
import threading
from datetime import date
from typing import Any

from langchain_core.messages import AIMessage

from tradeassist.models import ScriptedChatModel
from tradeassist.rag.dense import FakeEmbedder
from tradeassist.research.datasets import ResearchTask
from tradeassist.research.edgar import FilingRef
from tradeassist.research.evaluate import RunRecord, run_tasks
from tradeassist.research.filing_parse import ParsedFiling, Section
from tradeassist.research.graph import build_research_graph, run_task
from tradeassist.research.sft import select_sft, sft_example, tool_schemas
from tradeassist.research.store import CorpusStore
from tradeassist.research.tools import ResearchContext


def _ctx() -> ResearchContext:
    store = CorpusStore()
    body = (
        "Item 7. MD&A\n" + "The effective tax rate for fiscal 2023 was 18.2%, compared with 26.3% in fiscal 2022. " * 5
    )
    ref = FilingRef("1", "LW", "10-K", "acc-1", date(2023, 7, 25), date(2023, 5, 28), "lw.htm", "https://sec/lw.htm")
    store.add_filing(ref, ParsedFiling(body, [Section("7", "Item 7. MD&A", 0, len(body))], []))
    return ResearchContext(tenant="t", as_of=date(2025, 4, 7), store=store, embedder=FakeEmbedder(64))


def _call(name: str, args: dict[str, object], i: int) -> AIMessage:
    return AIMessage("", tool_calls=[{"name": name, "args": args, "id": f"c{i}"}])


SCRIPT = [
    _call("sec_filing_search", {"ticker": "LW", "form_types": ["10-K"]}, 1),
    _call("parse_html_page", {"url": "https://sec/lw.htm", "key": "lw_10k"}, 2),
    _call("retrieve_information", {"prompt": "Effective tax rate 2023 and 2022? {{lw_10k}}"}, 3),
    _call("submit_final_result", {"final_result": "18.2% vs 26.3%. Delta: -810bps"}, 4),
]


def test_a_run_keeps_the_whole_conversation_in_chat_format() -> None:
    result = run_task(build_research_graph(ScriptedChatModel(responses=list(SCRIPT))), _ctx(), "LW tax rate change?")
    roles = [m["role"] for m in result.messages]
    assert roles == ["system", "user"] + ["assistant", "tool"] * 4
    assert "2025-04-07" in result.messages[0]["content"]
    call = result.messages[2]["tool_calls"][0]
    assert call["function"]["name"] == "sec_filing_search"
    assert json.loads(call["function"]["arguments"]) == {"ticker": "LW", "form_types": ["10-K"]}
    assert result.messages[3]["tool_call_id"] == call["id"]


def test_run_tasks_records_the_conversation() -> None:
    task = ResearchTask("t1", "xbrl", "LW tax rate change?", date(2025, 4, 7), "**-810bps**", "xbrl-yoy")
    lock = threading.Lock()

    def context_for(_: ResearchTask) -> ResearchContext:
        with lock:
            return _ctx()

    graph = build_research_graph(ScriptedChatModel(responses=list(SCRIPT)))
    (record,) = run_tasks([task], graph, context_for, model_name="m", workers=1)
    assert len(record.messages) == 10 and record.messages[-2]["role"] == "assistant"


def test_tool_schemas_hide_the_injected_runtime() -> None:
    schemas = {s["function"]["name"]: s["function"]["parameters"] for s in tool_schemas()}
    assert set(schemas) == {
        "sec_filing_search",
        "parse_html_page",
        "retrieve_information",
        "get_financial_fact",
        "calculate",
        "submit_final_result",
    }
    assert set(schemas["parse_html_page"]["properties"]) == {"url", "key"}
    assert all("runtime" not in p.get("properties", {}) for p in schemas.values())


def _record(task_id: str, steps: int, answer: str = "done", messages: list[dict[str, Any]] | None = None) -> RunRecord:
    convo = messages or [
        {"role": "system", "content": "s"},
        {"role": "user", "content": "q"},
        {
            "role": "assistant",
            "content": "",
            "reasoning_content": "think",
            "tool_calls": [
                {
                    "id": "c1",
                    "type": "function",
                    "function": {"name": "calculate", "arguments": '{"expression": "1+1"}'},
                }
            ],
        },
        {"role": "tool", "tool_call_id": "c1", "content": "2"},
    ]
    return RunRecord(task_id, "xbrl", "xbrl-yoy", "teacher", answer, True, None, 1, steps, messages=convo)


def test_an_example_has_messages_and_tools_without_reasoning() -> None:
    example = sft_example(_record("a", 2))
    assistant = example["messages"][2]
    assert "reasoning_content" not in assistant
    assert assistant["tool_calls"][0]["function"]["arguments"] == {
        "expression": "1+1"
    }  # a dict, as chat templates expect
    assert {t["function"]["name"] for t in example["tools"]} >= {"calculate", "submit_final_result"}


def test_selection_keeps_the_shortest_correct_run_per_task() -> None:
    records = [_record("a", 5), _record("a", 3), _record("b", 2), _record("c", 2), _record("held", 2)]
    correct = {("a", 5): True, ("a", 3): True, ("b", 2): False, ("c", 2): True, ("held", 2): True}
    graded = [(r, correct[(r.task_id, r.steps)]) for r in records]
    long_c = _record("c", 2, messages=[{"role": "user", "content": "x" * 500}])
    graded[3] = (long_c, True)
    kept = select_sft(graded, exclude={"held"}, max_chars=400)
    assert [(r.task_id, r.steps) for r in kept] == [("a", 3)]
