"""Several agents on one question: who hands out the work, what comes back, one budget for all, and where a wrong figure was lost."""

import json
import re
import threading
from collections.abc import Callable, Sequence
from datetime import date
from importlib.util import find_spec
from pathlib import Path
from typing import Any

import pytest
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.utils.function_calling import convert_to_openai_tool

from tradeassist.rag.dense import FakeEmbedder
from tradeassist.research.datasets import ResearchTask
from tradeassist.research.edgar import FilingRef
from tradeassist.research.filing_parse import ParsedFiling, Section
from tradeassist.research.store import CorpusStore
from tradeassist.research.team import (
    NoCompany,
    Team,
    TeamRecord,
    ask_by_company,
    ask_planned,
    ask_single,
    ask_supervisor,
    brief,
    for_one_company,
    most_agreed,
    run_arm,
    saved_lookups,
    where_it_went_wrong,
    write_answer,
)
from tradeassist.research.tools import Budget, ResearchContext
from tradeassist.research.wide_questions import PartsTask

QUESTION = "What was the net margin of AAA and BBB? End with one line that says Highest: and the ticker."
MARGIN = {"AAA": "10.00%", "BBB": "20.00%"}

needs_deepagents = pytest.mark.skipif(find_spec("deepagents") is None, reason="deepagents is an optional extra: team")


class ByRole(BaseChatModel):
    """A test model that answers by role: the tools it was given say which agent is asking."""

    reply: Callable[[str, list[BaseMessage]], AIMessage]
    names: tuple[str, ...] = ()

    @property
    def _llm_type(self) -> str:
        return "by-role"

    def bind_tools(self, tools: Sequence[Any], **kwargs: Any) -> Any:
        names = tuple(sorted(convert_to_openai_tool(t)["function"]["name"] for t in tools))
        return ByRole(reply=self.reply, names=names)

    def _generate(
        self, messages: list[BaseMessage], stop: Any = None, run_manager: Any = None, **kwargs: Any
    ) -> ChatResult:
        role = (
            "planner"
            if self.names == ("Plan",)
            else "supervisor"
            if "task" in self.names
            else "researcher"
            if "submit_finding" in self.names
            else "writer"
            if len(self.names) == 2
            else "single"
        )
        message = self.reply(role, messages)
        sent = 10 * len(messages)  # a conversation that grows costs more to send every time
        message.usage_metadata = {"input_tokens": sent, "output_tokens": 2, "total_tokens": sent + 2}
        return ChatResult(generations=[ChatGeneration(message=message)])


def _call(name: str, **args: Any) -> dict[str, Any]:
    return {"name": name, "args": args, "id": f"{name}-{abs(hash(json.dumps(args, sort_keys=True))) % 10**8}"}


def _say(*calls: dict[str, Any]) -> AIMessage:
    return AIMessage("", tool_calls=list(calls))


def _company(messages: list[BaseMessage]) -> str:
    asked = messages[-1] if len(messages) == 1 else messages[1]
    return str(re.findall(r"AAA|BBB", str(asked.content))[0])


def _plan(*tickers: str) -> AIMessage:
    lookups = [{"subject": t, "request": f"Net margin of {t} for its latest fiscal year"} for t in tickers]
    return _say(_call("Plan", lookups=lookups))


def _finding(ticker: str) -> AIMessage:
    figure = {"name": "net margin", "value": MARGIN[ticker], "period": "fiscal 2024", "source": f"https://sec/{ticker}"}
    return _say(_call("submit_finding", answer=f"{ticker}'s margin was strong.", figures=[figure]))


@pytest.fixture
def ctx(tmp_path: Path) -> ResearchContext:
    corpus = CorpusStore(tmp_path / "corpus.duckdb")
    for ticker in MARGIN:
        ref = FilingRef(
            ticker, ticker, "10-K", f"a-{ticker}", date(2025, 2, 1), date(2024, 12, 31), "", f"https://sec/{ticker}"
        )
        corpus.add_filing(ref, ParsedFiling("Net margin.", [Section("7", "Item 7", 0, 11)], []))
    corpus.con.close()
    store = CorpusStore(tmp_path / "corpus.duckdb", read_only=True)
    return ResearchContext("t", date(2025, 4, 7), store, FakeEmbedder(8), budget=Budget(40))


def test_code_hands_out_the_plan_and_the_researchers_work_at_once(ctx: ResearchContext) -> None:
    together, shown = threading.Barrier(2, timeout=10), []

    def reply(role: str, messages: list[BaseMessage]) -> AIMessage:
        if role == "planner":
            return _plan("AAA", "BBB")
        if role == "researcher":
            together.wait()  # breaks, and fails the test, when the second researcher starts only after the first ends
            return _finding(_company(messages))
        shown.append(str(messages[-1].content))
        return _say(_call("submit_final_result", final_result="AAA 10.00%, BBB 20.00%. Highest: BBB"))

    result = ask_planned(Team(ByRole(reply=reply)), ctx, QUESTION)
    assert result.final == "AAA 10.00%, BBB 20.00%. Highest: BBB" and result.error is None
    assert [x.subject for x in result.lookups] == ["AAA", "BBB"]
    assert result.lookups[1].figures[0]["value"] == "20.00%"
    assert len(shown) == 1 and QUESTION in shown[0]
    assert "net margin: 20.00% (fiscal 2024; https://sec/BBB)" in shown[0]


def test_a_plan_with_one_lookup_goes_to_the_single_agent_as_it_was_asked(ctx: ResearchContext) -> None:
    asked = []

    def reply(role: str, messages: list[BaseMessage]) -> AIMessage:
        if role == "planner":
            return _plan("AAA")
        assert role == "single"
        asked.append(str(messages[-1].content))
        return _say(_call("submit_final_result", final_result="done"))

    result = ask_planned(Team(ByRole(reply=reply)), ctx, QUESTION)
    assert result.final == "done" and asked == [QUESTION] and result.lookups == []


def test_code_can_split_a_question_and_leaves_the_users_words_as_they_are(ctx: ResearchContext) -> None:
    together, told = threading.Barrier(2, timeout=10), {}

    def reply(role: str, messages: list[BaseMessage]) -> AIMessage:
        assert role in ("researcher", "writer")  # nobody makes a plan, so nobody can tell the question in other words
        if role == "researcher":
            told[_company(messages)] = str(messages[1].content)
            together.wait()
            return _finding(_company(messages))
        return _say(_call("submit_final_result", final_result="AAA 10.00%, BBB 20.00%. Highest: BBB"))

    result = ask_by_company(Team(ByRole(reply=reply)), ctx, QUESTION)
    assert result.final == "AAA 10.00%, BBB 20.00%. Highest: BBB" and result.error is None
    assert [x.subject for x in result.lookups] == ["AAA", "BBB"] == [a["subject"] for a in result.plan]
    assert "What was the net margin of AAA? End with one line" in told["AAA"] and "BBB" not in told["AAA"]
    assert "What was the net margin of BBB? End with one line" in told["BBB"] and "AAA" not in told["BBB"]


def test_a_question_about_one_company_is_not_split(ctx: ResearchContext) -> None:
    def reply(role: str, messages: list[BaseMessage]) -> AIMessage:
        assert role == "single"
        return _say(_call("submit_final_result", final_result="10.00%"))

    result = ask_by_company(Team(ByRole(reply=reply)), ctx, "What was the net margin of AAA?")
    assert (result.final, result.lookups, result.plan) == ("10.00%", [], [])


@pytest.mark.parametrize(
    ("question", "for_bbb"),
    [
        (
            "As of 2025, the ratio of each: AAA, BBB, CCC? Two decimals.",
            "As of 2025, the ratio of each: BBB? Two decimals.",
        ),
        ("Revenue of AAA, BBB and CCC in 2024", "Revenue of BBB in 2024"),
        ("Who earned more, AAA or BBB?", "Who earned more, BBB?"),
        (
            "Compare the margin of AAA with that of BBB.",
            "Compare the margin of AAA with that of BBB.",
        ),  # no list: as it is
    ],
)
def test_a_list_of_companies_is_cut_down_to_one(question: str, for_bbb: str) -> None:
    assert for_one_company(question, "BBB", ["AAA", "BBB", "CCC"]) == for_bbb


def test_an_unusable_plan_falls_back_to_the_single_agent(ctx: ResearchContext) -> None:
    def reply(role: str, messages: list[BaseMessage]) -> AIMessage:
        return (
            AIMessage("I would look up both.")
            if role == "planner"
            else _say(_call("submit_final_result", final_result="ok"))
        )

    assert ask_planned(Team(ByRole(reply=reply)), ctx, QUESTION).final == "ok"


def test_a_researcher_is_told_whose_figure_it_is(ctx: ResearchContext) -> None:
    # In our first trial the planner named the company beside the request and not in it. The code passed on only the
    # request, and four researchers for four companies all came back with the figures of a fifth one.
    asked = []

    def reply(role: str, messages: list[BaseMessage]) -> AIMessage:
        if role == "planner":
            request = "The current ratio for the most recent fiscal year"
            return _say(_call("Plan", lookups=[{"subject": t, "request": request} for t in ("AAA", "BBB")]))
        if role == "researcher":
            asked.append(str(messages[1].content))
            return _finding(_company(messages))
        return _say(_call("submit_final_result", final_result="x"))

    ask_planned(Team(ByRole(reply=reply)), ctx, QUESTION)
    first, second = sorted(asked)
    assert first.startswith("AAA: The current ratio") and second.startswith("BBB: The current ratio")
    # In the second trial everybody got the whole question, and then everybody looked up every company.
    assert "BBB" not in first and "AAA" not in second


def test_the_company_is_the_one_the_user_wrote_whatever_else_the_request_says(ctx: ResearchContext) -> None:
    # "CB" became "CB (Coinbase)" on the way to a researcher. CB is Chubb.
    text = brief(ctx, QUESTION, "Find AAA's (Triple Rockets) net margin")
    assert "Company: AAA, as the user wrote it" in text and "BBB" not in text
    alone = brief(ctx, "What was the net margin of AAA?", "Find the net margin")  # there is only one it can mean
    assert "Company: AAA" in alone
    unknown = "What was the net margin of the oldest bank in town?"
    assert unknown in brief(ctx, unknown, "Find the net margin")  # nothing to go by but the user's own words


def test_a_request_that_names_no_company_is_sent_back(ctx: ResearchContext) -> None:
    with pytest.raises(NoCompany, match="AAA, BBB"):
        brief(ctx, QUESTION, "Find the net margin for the latest fiscal year")


def test_an_answer_in_plain_words_counts_for_everybody(ctx: ResearchContext) -> None:
    def reply(role: str, messages: list[BaseMessage]) -> AIMessage:
        if role == "planner":
            return _plan("AAA", "BBB")
        return AIMessage("AAA had 10.00%." if role == "researcher" else "AAA 10.00%, BBB 20.00%")  # never the tool

    team = Team(ByRole(reply=reply))
    planned = ask_planned(team, ctx, QUESTION)
    assert planned.final == "AAA 10.00%, BBB 20.00%" and planned.error == "no_submit"  # the slip stays on record
    assert planned.lookups[0].answer == "AAA had 10.00%." and planned.lookups[0].error is None
    single = ask_single(team, ctx, QUESTION)
    assert single.final == "AAA 10.00%, BBB 20.00%" and single.error == "no_submit"


def test_the_writer_learns_what_an_unfinished_lookup_had_tried(ctx: ResearchContext) -> None:
    shown = []

    def reply(role: str, messages: list[BaseMessage]) -> AIMessage:
        if role == "planner":
            return _plan("AAA", "BBB")
        if role == "researcher" and _company(messages) == "BBB":
            return _say(_call("calculate", expression=f"{len(messages)}*2"))  # calculates until it is stopped
        if role == "researcher":
            return _finding("AAA")
        shown.append(str(messages[-1].content))
        return _say(_call("submit_final_result", final_result="AAA 10.00%; BBB could not be found"))

    result = ask_planned(Team(ByRole(reply=reply), lookup_steps=4), ctx, QUESTION)
    assert result.lookups[1].error == "step_limit" and result.final is not None
    unfinished = shown[0].split("2. BBB")[1]
    assert "stopped without a result (step_limit)" in unfinished and "calculate (4)" in unfinished
    assert "Asked again in the same words it will stop in the same way" in unfinished


def test_whoever_has_one_call_left_is_told_to_hand_in(ctx: ResearchContext) -> None:
    told = {}

    def reply(role: str, messages: list[BaseMessage]) -> AIMessage:
        if role == "planner":
            return _plan("AAA", "BBB")
        if "last step" in str(messages[-1].content):
            told[role] = str(messages[-1].content)
            return (
                _finding(_company(messages))
                if role == "researcher"
                else _say(_call("submit_final_result", final_result="late"))
            )
        return _say(_call("calculate", expression=f"{len(messages)}+1"))

    team = Team(ByRole(reply=reply), lookup_steps=5)
    result = ask_planned(team, ctx, QUESTION)
    assert [x.error for x in result.lookups] == [None, None] and [x.run.steps for x in result.lookups] == [5, 5]
    assert "submit_finding" in told["researcher"]
    ctx.budget = Budget(6)  # the agent alone has no step limit of its own, only the budget
    alone = ask_single(team, ctx, QUESTION)
    assert alone.final == "late" and alone.error is None and alone.calls == 6
    assert "submit_final_result" in told["single"]


@needs_deepagents
def test_the_supervisor_model_hands_out_the_work_itself(ctx: ResearchContext) -> None:
    together = threading.Barrier(2, timeout=10)

    def reply(role: str, messages: list[BaseMessage]) -> AIMessage:
        if role == "single":  # the researcher of this team is the single agent itself
            together.wait()
            return _say(
                _call("submit_final_result", final_result=f"{_company(messages)} margin {MARGIN[_company(messages)]}")
            )
        assert role == "supervisor"
        if messages[-1].type != "tool":
            assert "2025-04-07" in str(messages[0].content)
            tasks = [_call("task", description=f"Net margin of {t}", subagent_type="researcher") for t in MARGIN]
            return _say(*tasks)
        assert [str(m.content) for m in messages[-2:]] == ["AAA margin 10.00%", "BBB margin 20.00%"]
        return _say(_call("submit_final_result", final_result="Highest: BBB"))

    result = ask_supervisor(Team(ByRole(reply=reply)), ctx, QUESTION)
    assert result.final == "Highest: BBB" and result.error is None
    assert sorted(x.request for x in result.lookups) == ["Net margin of AAA", "Net margin of BBB"]


@needs_deepagents
def test_the_supervisor_is_asked_which_company_before_anybody_starts(ctx: ResearchContext) -> None:
    def reply(role: str, messages: list[BaseMessage]) -> AIMessage:
        assert role == "supervisor"  # no researcher is sent out
        if messages[-1].type != "tool":
            return _say(_call("task", description="Find the net margin", subagent_type="researcher"))
        assert "AAA, BBB" in str(messages[-1].content)
        return _say(_call("submit_final_result", final_result="ok"))

    result = ask_supervisor(Team(ByRole(reply=reply)), ctx, QUESTION)
    assert result.final == "ok" and result.lookups == [] and result.calls == 2


@needs_deepagents
def test_a_lookup_that_failed_tells_the_supervisor_something_it_can_use(ctx: ResearchContext) -> None:
    seen = []

    def reply(role: str, messages: list[BaseMessage]) -> AIMessage:
        if role == "single":
            assert "Company: AAA" in str(messages[1].content)
            return _say(_call("calculate", expression=f"{len(messages)}+1"))
        if messages[-1].type != "tool":
            return _say(_call("task", description="Net margin of AAA", subagent_type="researcher"))
        seen.append(str(messages[-1].content))
        return _say(_call("submit_final_result", final_result="AAA is not available"))

    ask_supervisor(Team(ByRole(reply=reply), lookup_steps=3), ctx, QUESTION)
    assert "stopped without a result (step_limit)" in seen[0] and "calculate (3)" in seen[0]


@needs_deepagents
def test_the_supervisor_is_reminded_once_to_submit(ctx: ResearchContext) -> None:
    replies = iter([AIMessage("BBB."), AIMessage("Still BBB."), AIMessage("never asked")])
    result = ask_supervisor(Team(ByRole(reply=lambda role, messages: next(replies))), ctx, QUESTION)
    assert result.final == "Still BBB." and result.error == "no_submit"
    assert next(replies).content == "never asked"


def test_everyone_spends_from_one_budget_and_the_last_calls_are_kept_for_the_answer(ctx: ResearchContext) -> None:
    def reply(role: str, messages: list[BaseMessage]) -> AIMessage:
        if role == "planner":
            return _plan("AAA", "BBB")
        if role == "researcher":
            return _say(_call("calculate", expression=f"{len(messages)}+1"))  # keeps calculating
        return _say(_call("submit_final_result", final_result="what we have"))

    ctx.budget = Budget(12)
    result = ask_planned(Team(ByRole(reply=reply)), ctx, QUESTION)
    assert {x.error for x in result.lookups} == {"budget"}
    # 1 for the plan, 8 for the researchers, 3 kept back; the writer needs one of those
    assert result.final == "what we have" and result.error is None and result.calls == 10


@needs_deepagents
def test_the_supervisor_and_its_researchers_share_the_budget_too(ctx: ResearchContext) -> None:
    def reply(role: str, messages: list[BaseMessage]) -> AIMessage:
        if role == "supervisor":
            return _say(
                _call("task", description=f"Net margin of AAA, try {len(messages)}", subagent_type="researcher")
            )
        return _say(_call("submit_final_result", final_result="AAA margin 10.00%"))

    ctx.budget = Budget(7)
    result = ask_supervisor(Team(ByRole(reply=reply)), ctx, QUESTION)
    assert result.error == "budget" and result.calls == 7
    # supervisor, lookup, supervisor, lookup, supervisor; three calls are kept for the supervisor, which wastes them too
    assert [x.error for x in result.lookups] == [None, None, "budget", "budget", "budget"]


def test_tokens_add_up_over_the_whole_team(ctx: ResearchContext) -> None:
    def reply(role: str, messages: list[BaseMessage]) -> AIMessage:
        if role == "planner":
            return _plan("AAA", "BBB")
        if role == "researcher":
            return _finding(_company(messages)) if len(messages) > 2 else _say(_call("calculate", expression="1+1"))
        return _say(_call("submit_final_result", final_result="x"))

    result = ask_planned(Team(ByRole(reply=reply)), ctx, QUESTION)
    # planner 20, each researcher 20 then 40, writer 20: what was sent, and the longest single prompt
    assert (result.calls, result.prompt_tokens, result.tokens, result.longest_prompt) == (6, 160, 172, 40)
    # with a prefix cache every conversation is computed once, at its longest: 20 + 40 + 40 + 20
    assert result.fresh_tokens == 120


def test_a_hand_off_in_words_leaves_the_fields_out(ctx: ResearchContext) -> None:
    shown = []

    def reply(role: str, messages: list[BaseMessage]) -> AIMessage:
        if role == "planner":
            return _plan("AAA", "BBB")
        if role == "researcher":
            return _finding(_company(messages))
        shown.append(str(messages[-1].content))
        return _say(_call("submit_final_result", final_result="x"))

    team = Team(ByRole(reply=reply))
    lookups = ask_planned(team, ctx, QUESTION).lookups
    write_answer(team, ctx, QUESTION, lookups, fields=False)
    assert "20.00%" in shown[0] and "BBB's margin was strong." in shown[0]
    assert "20.00%" not in shown[1] and "BBB's margin was strong." in shown[1]


def test_the_writing_step_can_be_run_again_from_a_saved_record(ctx: ResearchContext) -> None:
    shown = []

    def reply(role: str, messages: list[BaseMessage]) -> AIMessage:
        if role == "planner":
            return _plan("AAA", "BBB")
        if role == "researcher" and _company(messages) == "BBB":
            return _say(_call("calculate", expression=f"{len(messages)}*2"))
        if role == "researcher":
            return _finding("AAA")
        shown.append(str(messages[-1].content))
        return _say(_call("submit_final_result", final_result="x"))

    team = Team(ByRole(reply=reply), lookup_steps=3)
    tasks = [_item().task]
    [record] = run_arm(tasks, ask_planned, team, lambda t: ctx, "planned", calls_for=lambda t: 30, workers=1)
    write_answer(team, ctx, QUESTION, saved_lookups(TeamRecord(**json.loads(json.dumps(record.__dict__)))))
    assert len(shown) == 2 and shown[0] == shown[1]


def test_the_answer_most_others_agree_with_wins() -> None:
    assert most_agreed(["AAA 10.0%, BBB 30.0%", "AAA 10.0%, BBB 20.0%", "BBB: 20.00%; AAA: 10.00%"]) in (1, 2)
    assert most_agreed(["", "", "AAA 10%"]) == 2  # an unanswered run never wins
    assert most_agreed(["12.5%", "7.1%", "9.9%"]) == 0  # no two agree: the first one stands


def _item() -> PartsTask:
    task = ResearchTask("wide-2:x", "xbrl", QUESTION, date(2025, 4, 7), "", "wide-2", tickers=("AAA", "BBB"))
    return PartsTask(task, dict(MARGIN), "BBB")


def _record(answer: str, lookups: list[dict[str, Any]]) -> TeamRecord:
    return TeamRecord("wide-2:x", "xbrl", "wide-2", "team", answer, True, None, 0, 1, lookups=lookups)


def _looked_up(ticker: str, value: str | None) -> dict[str, Any]:
    figures = [{"name": "net margin", "value": value, "period": "", "source": ""}] if value else []
    error = None if value else "step_limit"
    return {"subject": ticker, "request": f"Net margin of {ticker}", "answer": "", "figures": figures, "error": error}


def test_a_wrong_figure_is_traced_to_the_place_it_was_lost() -> None:
    both = [_looked_up("AAA", "10.00%"), _looked_up("BBB", "20.00%")]
    assert where_it_went_wrong(_item(), _record("AAA 10.00%, BBB 20.00%", both)) == {"AAA": "right", "BBB": "right"}
    lost = where_it_went_wrong(_item(), _record("AAA 10.00%, BBB 2.00%", both))
    assert lost == {"AAA": "right", "BBB": "lost in the write-up"}
    wrong = where_it_went_wrong(_item(), _record("AAA 10.00%, BBB 2.00%", [both[0], _looked_up("BBB", "2.00%")]))
    assert wrong["BBB"] == "wrong in the lookup"
    assert (
        where_it_went_wrong(_item(), _record("AAA 10.00%", [both[0], _looked_up("BBB", None)]))["BBB"]
        == "lookup did not finish"
    )
    assert where_it_went_wrong(_item(), _record("AAA 10.00%", both[:1]))["BBB"] == "never handed out"


def test_records_of_an_arm_survive_a_round_trip_through_json(ctx: ResearchContext) -> None:
    def reply(role: str, messages: list[BaseMessage]) -> AIMessage:
        if role == "planner":
            return _plan("AAA", "BBB")
        return (
            _finding(_company(messages))
            if role == "researcher"
            else _say(_call("submit_final_result", final_result="x"))
        )

    def fresh(task: ResearchTask) -> ResearchContext:
        return ResearchContext(ctx.tenant, task.as_of, ctx.store, ctx.embedder)

    team = Team(ByRole(reply=reply))
    seen: list[TeamRecord] = []
    records = run_arm(
        [_item().task], ask_planned, team, fresh, "planned", calls_for=lambda t: 30, workers=1, on_done=seen.append
    )
    assert records == seen and records[0].calls == 4 and records[0].qtype == "wide-2" and records[0].submitted
    again = TeamRecord(**json.loads(json.dumps(records[0].__dict__)))
    assert again == records[0]
    assert [x["subject"] for x in again.lookups] == ["AAA", "BBB"]
    assert again.lookups[0]["messages"][0]["role"] == "system"  # the researcher's whole conversation is kept
    single = run_arm([_item().task], ask_single, team, fresh, "single", calls_for=lambda t: 30, workers=1)
    assert single[0].lookups == [] and single[0].calls == 1
