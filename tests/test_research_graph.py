"""Research graph: agent and tools loop until the answer is submitted; a step limit ends runaway runs."""

from datetime import date

from langchain_core.messages import AIMessage

from tradeassist.models import ScriptedChatModel
from tradeassist.rag.dense import FakeEmbedder
from tradeassist.research.edgar import FilingRef
from tradeassist.research.filing_parse import ParsedFiling, Section
from tradeassist.research.graph import build_research_graph, run_task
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


def test_search_parse_retrieve_submit() -> None:
    model = ScriptedChatModel(
        responses=[
            _call("sec_filing_search", {"ticker": "LW", "form_types": ["10-K"]}, 1),
            _call("parse_html_page", {"url": "https://sec/lw.htm", "key": "lw_10k"}, 2),
            _call("retrieve_information", {"prompt": "Effective tax rate 2023 and 2022? {{lw_10k}}"}, 3),
            _call("submit_final_result", {"final_result": "18.2% vs 26.3%. Delta: -810bps"}, 4),
        ]
    )
    result = run_task(build_research_graph(model), _ctx(), "What was LW's effective tax rate change?")
    assert result.final == "18.2% vs 26.3%. Delta: -810bps"
    assert result.tool_calls == 4 and result.error is None


def test_a_model_that_never_submits_hits_the_step_limit() -> None:
    model = ScriptedChatModel(responses=[_call("calculate", {"expression": "1+1"}, i) for i in range(60)])
    result = run_task(build_research_graph(model), _ctx(), "Loop forever", max_steps=5)
    assert result.final is None and result.error == "step_limit" and result.tool_calls <= 5


def test_a_plain_text_answer_is_reminded_once_to_submit() -> None:
    model = ScriptedChatModel(
        responses=[AIMessage("The rate fell by 810bps."), _call("submit_final_result", {"final_result": "-810bps"}, 1)]
    )
    result = run_task(build_research_graph(model), _ctx(), "Rate change?")
    assert result.final == "-810bps" and result.error is None
    assert [m["role"] for m in result.messages] == ["system", "user", "assistant", "user", "assistant", "tool"]


def test_a_model_that_ignores_the_reminder_is_flagged() -> None:
    model = ScriptedChatModel(responses=[AIMessage("It fell."), AIMessage("The rate fell by 810bps."), AIMessage("x")])
    result = run_task(build_research_graph(model), _ctx(), "Rate change?")
    assert result.final is None and result.error == "no_submit" and result.text == "The rate fell by 810bps."
    assert result.steps == 2  # one reminder, not a loop


def test_an_exact_repeat_of_a_call_is_pointed_out() -> None:
    search = {"ticker": "LW", "form_types": ["10-K"]}
    model = ScriptedChatModel(
        responses=[
            _call("sec_filing_search", search, 1),
            _call("sec_filing_search", search, 2),
            _call("sec_filing_search", {"ticker": "LW"}, 3),
            _call("parse_html_page", {"url": "https://sec/lw.htm", "key": "a"}, 4),
            _call("parse_html_page", {"url": "https://sec/lw.htm", "key": "a"}, 5),
            _call("submit_final_result", {"final_result": "done"}, 6),
        ]
    )
    result = run_task(build_research_graph(model), _ctx(), "Find the 10-K")
    replies = [m["content"] for m in result.messages if m["role"] == "tool"]
    assert result.final == "done"
    assert [r.startswith("Note: you have made this exact call 2 times") for r in replies] == [
        False,
        True,
        False,  # other arguments
        False,
        True,
        False,
    ]
    assert replies[1].endswith(replies[0])  # the result is still there, after the note


class _Broken(ScriptedChatModel):
    def invoke(self, *args: object, **kwargs: object) -> AIMessage:
        raise ValueError("maximum context length is 8192 tokens")


def test_model_errors_are_recorded_not_raised() -> None:
    result = run_task(build_research_graph(_Broken(responses=[])), _ctx(), "Anything")
    assert result.final is None and result.error is not None and result.error.startswith("model_error: ValueError")


def test_tool_names_are_recorded() -> None:
    model = ScriptedChatModel(
        responses=[
            _call("calculate", {"expression": "1+1"}, 1),
            _call("submit_final_result", {"final_result": "2"}, 2),
        ]
    )
    result = run_task(build_research_graph(model), _ctx(), "1+1?")
    assert result.tools == ["calculate", "submit_final_result"]
