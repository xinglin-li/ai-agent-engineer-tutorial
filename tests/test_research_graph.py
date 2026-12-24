"""Research graph: agent and tools loop until the answer is submitted; a step limit ends runaway runs."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, ToolMessage

from tradeassist.models import ScriptedChatModel
from tradeassist.rag.dense import FakeEmbedder
from tradeassist.research.edgar import FilingRef
from tradeassist.research.filing_parse import ParsedFiling, Section
from tradeassist.research.graph import TRIMMED, build_research_graph, run_task, trim_tool_results
from tradeassist.research.store import CorpusStore
from tradeassist.research.tools import Budget, BudgetSpent, ResearchContext, calculate, submit_final_result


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
    search: dict[str, object] = {"ticker": "LW", "form_types": ["10-K"]}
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


def _conversation() -> list[AnyMessage]:
    results = [ToolMessage(f"result {i} " + "x" * 400, tool_call_id=f"c{i}", name="calculate") for i in range(4)]
    out: list[AnyMessage] = [HumanMessage("Q")]
    for i, r in enumerate(results):
        args: dict[str, object] = {"expression": str(i)}
        out += [_call("calculate", args, i), r]
    return out


def test_trimming_cuts_only_the_older_tool_results() -> None:
    before = _conversation()
    after = trim_tool_results(before, last=2, keep=8)
    tools = [str(m.content) for m in after if isinstance(m, ToolMessage)]
    assert tools[0] == "result 0\n" + TRIMMED and tools[1] == "result 1\n" + TRIMMED
    assert tools[2:] == [str(m.content) for m in before if isinstance(m, ToolMessage)][2:]
    assert [type(m) for m in after] == [type(m) for m in before]  # every call keeps its answer
    assert "x" * 400 in str(before[2].content)  # the stored conversation is untouched
    dropped = trim_tool_results(before, last=1)
    assert [str(m.content) for m in dropped if isinstance(m, ToolMessage)][:3] == [TRIMMED] * 3


def test_trimming_never_makes_a_result_longer() -> None:
    short: list[AnyMessage] = [HumanMessage("Q"), _call("calculate", {"expression": "1+1"}, 1)]
    short += [ToolMessage("2", tool_call_id="c1"), _call("calculate", {"expression": "2+2"}, 2)]
    short += [ToolMessage("4", tool_call_id="c2")]
    assert trim_tool_results(short, last=1) == short


def test_the_model_sees_the_view_and_the_record_keeps_everything() -> None:
    seen: list[list[AnyMessage]] = []

    def view(messages: list[AnyMessage]) -> list[AnyMessage]:
        seen.append(trim_tool_results(messages, last=0))
        return seen[-1]

    long = "The effective tax rate 2023? {{lw_10k}}"
    model = ScriptedChatModel(
        responses=[
            _call("parse_html_page", {"url": "https://sec/lw.htm", "key": "lw_10k"}, 1),
            _call("retrieve_information", {"prompt": long}, 2),
            _call("submit_final_result", {"final_result": "18.2%"}, 3),
        ]
    )
    result = run_task(build_research_graph(model, view=view), _ctx(), "Q")
    assert result.final == "18.2%" and len(seen) == 3
    assert str(seen[-1][-1].content) == TRIMMED
    assert any("18.2%" in str(m["content"]) for m in result.messages if m["role"] == "tool")


def test_a_shared_budget_ends_the_run_with_its_own_reason() -> None:
    model = ScriptedChatModel(responses=[_call("calculate", {"expression": f"{i}+1"}, i) for i in range(9)])
    ctx = _ctx()
    ctx.budget = Budget(3)
    result = run_task(build_research_graph(model), ctx, "Loop", max_steps=20)
    assert result.error == "budget" and result.final is None and result.steps == 3
    assert ctx.budget.used == 3


def test_a_budget_is_never_overspent_by_agents_working_at_once() -> None:
    budget = Budget(50)

    def spend(_: int) -> int:
        try:
            budget.take()
        except BudgetSpent:
            return 0
        return 1

    with ThreadPoolExecutor(max_workers=16) as pool:
        assert sum(pool.map(spend, range(400))) == 50


def test_prompt_tokens_are_counted_apart_and_the_longest_prompt_is_kept() -> None:
    def used(message: AIMessage, prompt: int, reply: int) -> AIMessage:
        message.usage_metadata = {"input_tokens": prompt, "output_tokens": reply, "total_tokens": prompt + reply}
        return message

    model = ScriptedChatModel(
        responses=[
            used(_call("calculate", {"expression": "1+1"}, 1), 100, 7),
            used(_call("submit_final_result", {"final_result": "2"}, 2), 130, 5),
        ]
    )
    result = run_task(build_research_graph(model), _ctx(), "1+1?")
    assert (result.tokens, result.prompt_tokens, result.longest_prompt) == (242, 230, 130)


def test_the_same_loop_runs_with_other_tools_and_instructions() -> None:
    seen: list[list[AnyMessage]] = []

    class Watched(ScriptedChatModel):
        def invoke(self, messages: list[AnyMessage], *args: object, **kwargs: object) -> AIMessage:  # type: ignore[override]
            seen.append(messages)
            return super().invoke(messages)

    model = Watched(
        responses=[
            _call("sec_filing_search", {"ticker": "LW"}, 1),
            _call("submit_final_result", {"final_result": "ok"}, 2),
        ]
    )
    writer = build_research_graph(
        model, tools=[calculate, submit_final_result], prompt="Write the answer as of {as_of}."
    )
    result = run_task(writer, _ctx(), "Q", prompt="Write the answer as of {as_of}.")
    assert str(seen[0][0].content) == "Write the answer as of 2025-04-07."
    assert result.messages[0]["content"] == "Write the answer as of 2025-04-07."
    assert "sec_filing_search is not a valid tool" in str(result.messages[3]["content"])  # not in this agent's tool set
    assert result.final == "ok"
