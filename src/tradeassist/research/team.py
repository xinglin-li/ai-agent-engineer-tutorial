"""One agent or several on the same question, with the same model, tools and budget of model calls.

- `ask_single`: the research agent alone, as the product runs it.
- `ask_planned`: the model writes a plan of independent lookups, code hands every lookup to its own researcher at the same
  time, each researcher returns fields (figure, value, period, source), and the model writes the answer from those. A plan
  with a single lookup is a question that does not split, and goes to the research agent as it was asked.
- `ask_by_company`: code splits the question, one researcher per company the user named, and nobody writes a plan. Each one
  reads the user's own sentence with only its company in it. It came last, after reading what the plans had done to the exam's
  questions: asked for "the most recent fiscal year as of April 7, 2025", they asked for "2024".
- `ask_supervisor`: the model decides at every turn what to hand out, through the `task` tool of deepagents. A researcher is
  the research agent itself and answers in words.

A researcher sees its own request and its own tool results, so no context carries every filing. What that costs is the
hand-off: a figure can be asked for wrongly, found wrongly, or lost when the answer is written. `where_it_went_wrong`
tells these apart for questions with a known answer per company.

What a researcher is told (`brief`) took three attempts. The bare request: the company stood in another field, and four
researchers for four companies came back with the figures of a fifth one. The whole question of the user: everybody
looked up every company. Now code adds the company, spelled as the user wrote it, and nothing about the others.

Four more rules come from reading the failures of the trials, and hold for one agent and for teams alike: an answer in
plain words counts when the reminder to submit it was ignored; whoever has one call left is told to hand in what it has;
the last calls of a budget are kept for whoever writes the answer; and a lookup that stopped says what it had tried,
because "did not finish" made a supervisor ask the same thing until the budget was gone.
"""

from __future__ import annotations

import json
import operator
import re
import time
from collections import Counter
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, replace
from typing import Annotated, Any, NotRequired, TypedDict

from langchain.agents import AgentState, create_agent
from langchain.agents.middleware import AgentMiddleware, hook_config
from langchain.tools import ToolRuntime, tool
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.runnables import RunnableLambda
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from langgraph.types import Command, Send
from pydantic import BaseModel, Field

from tradeassist.research.datasets import ResearchTask
from tradeassist.research.evaluate import RunRecord
from tradeassist.research.grade import _matches, extract_numbers
from tradeassist.research.graph import (
    SUBMIT_REMINDER,
    SYSTEM_PROMPT,
    ResearchResult,
    _note_repeats,
    _tokens,
    build_research_graph,
    run_task,
)
from tradeassist.research.tools import RESEARCH_TOOLS, ResearchContext, calculate, submit_final_result
from tradeassist.research.wide_questions import PartsTask, grade_parts

MOST_LOOKUPS = 12
NO_STEP_LIMIT = 500  # the shared budget of model calls ends a run, not its own step limit
KEPT_BACK = 3  # calls no researcher may use, so that somebody can still write the answer

PLANNER_PROMPT = """You plan the research for a financial question. Answer as if the current date is {as_of}.
List the lookups that can run at the same time, one per company or independent item. Each goes to a researcher who sees only
that request, so it must be complete on its own: the company, the figure with its definition, the period and the date.
Write tickers and names exactly as the question does, and do not add a company name yourself. Ask for figures as filed.
Do not list arithmetic or comparisons; they are done afterwards from the findings.
When the question is about one company, or one step needs the result of another, list a single lookup: the question itself."""

FINISH = "When you have the answer, call submit_final_result with it; nothing else reaches the user."
RESEARCHER_PROMPT = SYSTEM_PROMPT.replace(
    FINISH, "When you have the answer, call submit_finding with it; nothing else reaches your team."
)
FINDING_REMINDER = "Your finding reaches the team only through submit_finding. Call it now with your complete finding."
LAST_CALL = (
    "This is your last step. Call submit_final_result now with the best answer you have, and say what is missing."
)
LAST_FINDING = "This is your last step. Call submit_finding now with what you have found, and say what is missing."
BRIEF = """{part}

{company}
Give every figure exactly as filed, with all its digits."""
COMPANY = "Company: {tickers}, as the user wrote it. If the text above names another company, that name is wrong."
WHOLE_QUESTION = "It belongs to this question of the user: {question}\nWork only on your part; colleagues do the rest."

WRITER_PROMPT = """You write the final answer to a financial question from the findings of your researchers.
Answer as if the current date is {as_of}. Use only their findings and add no figures of your own; calculate does arithmetic
on them. If a lookup did not finish or its figure is missing, say so instead of guessing. Follow the format the question asks
for, give percentages to two decimal places, and list the sources. When the answer is ready, call submit_final_result with
it; nothing else reaches the user."""

SUPERVISOR_PROMPT = """You lead a team that answers financial questions. Answer as if the current date is {as_of}.
You cannot look anything up yourself: hand lookups to researchers with the task tool. A researcher handles one company or one
independent item and sees only your description, so include the company, the figure with its definition, the period and the
date. Write tickers and names exactly as the question does, and do not add a company name yourself. Start researchers whose work does not depend on each other in the same message; when a step needs an earlier result,
wait for it. calculate does arithmetic on their findings. Follow the format the question asks for, give percentages to two
decimal places, and list the sources. When you have the answer, call submit_final_result with it; nothing else reaches the
user."""
RESEARCHER = (
    "Looks up figures for one company or item in SEC filings and XBRL data, and reports them with their sources."
)


class Ask(BaseModel):
    """One lookup for one researcher."""

    subject: str = Field(description="The company's ticker, or the item this lookup is about")
    request: str = Field(description="The complete request: company, figure with its definition, period and date")


class Plan(BaseModel):
    """The lookups that can run at the same time."""

    lookups: list[Ask] = Field(min_length=1, max_length=MOST_LOOKUPS)


class Figure(BaseModel):
    name: str = Field(description="What the figure is, e.g. 'net profit margin'")
    value: str = Field(
        description="The figure exactly as filed, with all its digits, its sign and its unit, e.g. '$1,234,567 thousand'"
    )
    period: str = Field(description="The period or date it is for, e.g. 'fiscal year ended 2024-12-31'")
    source: str = Field(description="The filing URL, or the XBRL tag and accession number")


@tool
def submit_finding(answer: str, figures: list[Figure], runtime: ToolRuntime[ResearchContext]) -> Command[None]:
    """Hand your finding to the team: `answer` in full sentences with every figure in it, and the same figures as fields."""
    body = json.dumps({"answer": answer, "figures": [f.model_dump() for f in figures]})
    message = ToolMessage("Finding handed over.", tool_call_id=runtime.tool_call_id or "")
    return Command(update={"final": body, "messages": [message]})


@dataclass(frozen=True)
class Lookup:
    """One piece of work that was handed out, and what came back."""

    subject: str
    request: str
    answer: str  # in words; empty when the researcher stopped without a result
    figures: list[dict[str, str]]  # the hand-off as fields; empty when the researcher answers in words only
    error: str | None
    seconds: float
    run: ResearchResult


@dataclass(frozen=True)
class TeamResult:
    final: str | None  # the answer, also when it came in plain words
    error: str | None  # "no_submit" for such an answer, or why there is none
    calls: int  # model calls of everyone, from the shared budget
    lead: list[ResearchResult]  # whoever talks to the user: the agent alone, the planner and writer, or the supervisor
    lookups: list[Lookup] = field(default_factory=list)
    plan: list[dict[str, str]] = field(default_factory=list)

    @property
    def runs(self) -> list[ResearchResult]:
        return [*self.lead, *(x.run for x in self.lookups)]

    @property
    def tokens(self) -> int:
        return sum(r.tokens for r in self.runs)

    @property
    def prompt_tokens(self) -> int:
        return sum(r.prompt_tokens for r in self.runs)

    @property
    def fresh_tokens(self) -> int:
        """Prompt tokens nobody had sent before. A conversation only grows, so with a prefix cache each one is computed
        once, at its longest, and everything else it sends comes from the cache."""
        return sum(r.longest_prompt for r in self.runs)

    @property
    def longest_prompt(self) -> int:
        return max((r.longest_prompt for r in self.runs), default=0)


class _TeamState(TypedDict):
    question: str
    plan: list[Ask]
    lookups: Annotated[list[Lookup], operator.add]
    lead: Annotated[list[ResearchResult], operator.add]


class _Handed(TypedDict):
    ask: Ask
    question: str


class Team:
    """One model in every role a question may need. The graphs are built once and shared by all questions."""

    def __init__(self, model: BaseChatModel, lookup_steps: int = 16) -> None:
        self.model, self.lookup_steps = model, lookup_steps
        self.single = build_research_graph(model, last_call=LAST_CALL)
        self.researcher = build_research_graph(
            model,
            tools=[*RESEARCH_TOOLS[:-1], submit_finding],
            prompt=RESEARCHER_PROMPT,
            reminder=FINDING_REMINDER,
            last_call=LAST_FINDING,
        )
        self.writer = build_research_graph(
            model, tools=[calculate, submit_final_result], prompt=WRITER_PROMPT, last_call=LAST_CALL
        )
        self.planner = model.with_structured_output(Plan, include_raw=True)
        self.planned = self._planned()

    def _planned(self) -> Any:
        """plan -> one researcher per lookup, all at once -> write; or the research agent alone when nothing splits."""

        def plan(state: _TeamState, runtime: Runtime[ResearchContext]) -> dict[str, Any]:
            asks, run = make_plan(self, runtime.context, state["question"])
            return {"plan": asks, "lead": [run]}

        def hand_out(state: _TeamState) -> str | list[Send]:
            if len(state["plan"]) < 2:
                return "alone"
            return [Send("look_up", {"ask": a, "question": state["question"]}) for a in state["plan"]]

        def one_lookup(state: _Handed, runtime: Runtime[ResearchContext]) -> dict[str, Any]:
            ask = state["ask"]
            return {"lookups": [look_up(self, runtime.context, ask.request, state["question"], ask.subject)]}

        def write(state: _TeamState, runtime: Runtime[ResearchContext]) -> dict[str, Any]:
            return {"lead": [write_answer(self, runtime.context, state["question"], state["lookups"])]}

        def alone(state: _TeamState, runtime: Runtime[ResearchContext]) -> dict[str, Any]:
            return {"lead": [run_task(self.single, runtime.context, state["question"], NO_STEP_LIMIT)]}

        graph = StateGraph(_TeamState, context_schema=ResearchContext)
        graph.add_node("plan", plan)
        graph.add_node("look_up", one_lookup)
        graph.add_node("write", write)
        graph.add_node("alone", alone)
        graph.add_edge(START, "plan")
        graph.add_conditional_edges("plan", hand_out, ["look_up", "alone"])
        graph.add_edge("look_up", "write")
        graph.add_edge("write", END)
        graph.add_edge("alone", END)
        return graph.compile()


def make_plan(team: Team, ctx: ResearchContext, question: str) -> tuple[list[Ask], ResearchResult]:
    """The planner's lookups; none when its reply cannot be read, which sends the question to the single agent."""
    if ctx.budget is not None:
        ctx.budget.take()
    system = PLANNER_PROMPT.format(as_of=ctx.as_of.isoformat())
    asks: list[Ask] = []
    error, used, sent = None, 0, 0
    try:
        reply: Any = team.planner.invoke([SystemMessage(system), HumanMessage(question)])
        raw, parsed = reply["raw"], reply["parsed"]
        used, sent = _tokens(raw), _tokens(raw, "input_tokens")
        asks = list(parsed.lookups) if parsed else []
        error = None if parsed else "unusable plan"
    except Exception as err:  # a server failure or a reply cut off: the question still gets its single agent
        error = f"model_error: {type(err).__name__}: {str(err)[:200]}"
    text = json.dumps([a.model_dump() for a in asks])
    said = [{"role": "system", "content": system}, {"role": "user", "content": question}]
    said.append({"role": "assistant", "content": text})
    return asks, ResearchResult(text, 0, 1, error, None, [], used, said, sent, sent)


class NoCompany(ValueError):
    """A request that does not say which of the user's companies it is for."""


def _named(ctx: ResearchContext, text: str) -> list[str]:
    """The companies of our collection that a text names by ticker. One-letter tickers count only as "(NYSE:T)"."""
    words = re.findall(r"(?<![A-Za-z])[A-Z][A-Z.\-]*[A-Z](?![A-Za-z])", text)
    listed = re.findall(r"\((?:NYSE|NASDAQ)[^:)]*:\s*([A-Z.\-]+)\)", text)
    known = set(ctx.store.tickers())
    return list(dict.fromkeys(w for w in (*words, *listed) if w in known))


def brief(ctx: ResearchContext, question: str, request: str, subject: str = "") -> str:
    """What a researcher is told: its part, and the company as the user wrote it. The user's other companies stay out,
    because whoever sees them looks them up as well."""
    part = f"{subject}: {request}" if subject else request
    asked = _named(ctx, question)
    if not asked:  # nothing to compare with: the user's own words have to do
        return BRIEF.format(part=part, company=WHOLE_QUESTION.format(question=question))
    mine = asked if len(asked) == 1 else [t for t in _named(ctx, part) if t in asked]
    if not mine:
        raise NoCompany(
            f"This request does not say which company it is for. The user asked about {', '.join(asked)}. "
            "Name one of them in the request, spelled in the same way."
        )
    return BRIEF.format(part=part, company=COMPANY.format(tickers=", ".join(mine)))


def look_up(
    team: Team, ctx: ResearchContext, request: str, question: str, subject: str = "", fields: bool = True
) -> Lookup:
    """One researcher on one request. With `fields` it hands over figures as fields; without, it answers in words, and a
    request without a company goes back to whoever sent it (`NoCompany`)."""
    began = time.monotonic()
    graph, prompt = (team.researcher, RESEARCHER_PROMPT) if fields else (team.single, SYSTEM_PROMPT)
    try:
        message = brief(ctx, question, request, subject)
    except NoCompany:
        if not fields:
            raise
        part = f"{subject}: {request}"  # a plan is made once, so nobody can be asked again
        message = BRIEF.format(part=part, company=WHOLE_QUESTION.format(question=question))
    run = run_task(graph, replace(ctx, keep_back=KEPT_BACK), message, team.lookup_steps, prompt)
    found: dict[str, Any] = {"answer": run.final or run.text or "", "figures": []}
    if fields and run.final:
        found = json.loads(run.final)
    error = run.error if not found["answer"] and not found["figures"] else None
    seconds = round(time.monotonic() - began, 2)
    return Lookup(subject, request, found["answer"], found["figures"], error, seconds, run)


def _unfinished(x: Lookup) -> str:
    """What whoever asked can use when a lookup has no result: what it tried, and what it saw last."""
    tried = ", ".join(f"{name} ({n})" for name, n in Counter(x.run.tools).most_common()) or "nothing"
    results = [str(m["content"]) for m in x.run.messages if m["role"] == "tool"]
    last = f" The last thing it saw: {' '.join(results[-1].split())[:300]}" if results else ""
    return (
        f"This lookup stopped without a result ({x.error}). It had tried: {tried}.{last} Asked again in the same words "
        "it will stop in the same way: ask for less, ask differently, or answer without it."
    )


def _findings(lookups: Sequence[Lookup], fields: bool) -> str:
    parts = []
    for i, x in enumerate(lookups, 1):
        lines = [f"{i}. {x.subject or x.request}"]
        if x.error:
            lines.append(_unfinished(x))
        else:
            if fields:
                lines += [f"- {f['name']}: {f['value']} ({f['period']}; {f['source']})" for f in x.figures]
            lines.append(x.answer)
        parts.append("\n".join(lines))
    return "\n\n".join(parts)


def write_answer(
    team: Team, ctx: ResearchContext, question: str, lookups: Sequence[Lookup], fields: bool = True
) -> ResearchResult:
    """The final answer from the findings; `fields=False` shows the writer only what the researchers said in words."""
    message = f"Question: {question}\n\nFindings:\n\n{_findings(lookups, fields)}"
    return run_task(team.writer, ctx, message, NO_STEP_LIMIT, WRITER_PROMPT)


def _used(ctx: ResearchContext, runs: Sequence[ResearchResult]) -> int:
    return ctx.budget.used if ctx.budget is not None else sum(r.steps for r in runs)


def ask_single(team: Team, ctx: ResearchContext, question: str) -> TeamResult:
    run = run_task(team.single, ctx, question, NO_STEP_LIMIT)
    return TeamResult(run.final or run.text, run.error, _used(ctx, [run]), [run])


def ask_planned(team: Team, ctx: ResearchContext, question: str) -> TeamResult:
    start: _TeamState = {"question": question, "plan": [], "lookups": [], "lead": []}
    state = team.planned.invoke(start, context=ctx)
    lead, lookups = state["lead"], state["lookups"]
    plan = [a.model_dump() for a in state["plan"]]
    used = _used(ctx, [*lead, *(x.run for x in lookups)])
    return TeamResult(lead[-1].final or lead[-1].text, lead[-1].error, used, lead, lookups, plan)


def for_one_company(question: str, mine: str, asked: Sequence[str]) -> str:
    """The user's own words with the list of companies cut down to one. A question without a list stays as it is."""
    one = "(?:" + "|".join(re.escape(t) for t in sorted(asked, key=len, reverse=True)) + ")"
    return re.sub(rf"(?<![A-Za-z]){one}(?:(?:,\s*(?:and|or)?|\s+(?:and|or))\s*{one})+(?![A-Za-z])", mine, question)


def ask_by_company(team: Team, ctx: ResearchContext, question: str) -> TeamResult:
    companies = _named(ctx, question)
    if len(companies) < 2:
        return ask_single(team, ctx, question)
    asks = [Ask(subject=t, request=for_one_company(question, t, companies)) for t in companies]
    with ThreadPoolExecutor(len(asks)) as pool:
        lookups = list(pool.map(lambda a: look_up(team, ctx, a.request, question, a.subject), asks))
    lead = write_answer(team, ctx, question, lookups)
    used = _used(ctx, [lead, *(x.run for x in lookups)])
    return TeamResult(lead.final or lead.text, lead.error, used, [lead], lookups, [a.model_dump() for a in asks])


class _LeadState(AgentState[Any]):
    final: NotRequired[str | None]
    reminded: NotRequired[bool]


class _SameRules(AgentMiddleware[_LeadState, ResearchContext]):
    """What the research agent's own loop does, for the supervisor: spend from the shared budget, point out repeated calls,
    and remind once when the model answers in plain text."""

    state_schema = _LeadState

    def wrap_model_call(self, request: Any, handler: Callable[[Any], Any]) -> Any:
        budget = request.runtime.context.budget
        if budget is not None:
            if budget.left() <= 1:
                request = request.override(messages=[*request.messages, HumanMessage(LAST_CALL)])
            budget.take()
        return handler(request)

    def wrap_tool_call(self, request: Any, handler: Callable[[Any], Any]) -> Any:
        return _note_repeats(request, handler)

    @hook_config(can_jump_to=["model"])
    def after_model(self, state: _LeadState, runtime: Runtime[ResearchContext]) -> dict[str, Any] | None:
        last = state["messages"][-1]
        if state.get("reminded") or not isinstance(last, AIMessage) or last.tool_calls:
            return None
        return {"messages": [HumanMessage(SUBMIT_REMINDER)], "reminded": True, "jump_to": "model"}


def ask_supervisor(team: Team, ctx: ResearchContext, question: str) -> TeamResult:
    """The model hands out the work with the `task` tool of deepagents (`pip install tradeassist-sim[team]`).

    `create_deep_agent` would also give every call seven file tools; its subagent middleware on a plain agent gives only
    `task`, so the comparison measures the hand-off and not the extra tool descriptions."""
    from deepagents.backends import StateBackend
    from deepagents.middleware.subagents import CompiledSubAgent, SubAgentMiddleware

    lookups: list[Lookup] = []

    def researcher(state: dict[str, Any]) -> dict[str, Any]:
        try:
            found = look_up(team, ctx, str(state["messages"][-1].content), question, fields=False)
        except NoCompany as err:
            return {"messages": [AIMessage(str(err))]}
        lookups.append(found)
        return {"messages": [AIMessage(found.answer or _unfinished(found))]}

    helper: CompiledSubAgent = {"name": "researcher", "description": RESEARCHER, "runnable": RunnableLambda(researcher)}
    graph = create_agent(
        team.model,
        tools=[calculate, submit_final_result.model_copy(update={"return_direct": True})],
        system_prompt=SUPERVISOR_PROMPT.format(as_of=ctx.as_of.isoformat()),
        middleware=[_SameRules(), SubAgentMiddleware(backend=StateBackend(), subagents=[helper])],
        context_schema=ResearchContext,
    )
    lead = run_task(graph, ctx, question, NO_STEP_LIMIT, SUPERVISOR_PROMPT)
    used = _used(ctx, [lead, *(x.run for x in lookups)])
    return TeamResult(lead.final or lead.text, lead.error, used, [lead], lookups)


@dataclass(frozen=True)
class TeamRecord(RunRecord):
    calls: int = 0
    prompt_tokens: int = 0
    fresh_tokens: int = 0
    longest_prompt: int = 0
    plan: list[dict[str, str]] = field(default_factory=list)
    lookups: list[dict[str, Any]] = field(default_factory=list)


def _lookup_row(x: Lookup) -> dict[str, Any]:
    kept = {"steps": x.run.steps, "tools": x.run.tools, "tokens": x.run.tokens, "messages": x.run.messages}
    said = {"subject": x.subject, "request": x.request, "answer": x.answer, "figures": x.figures, "error": x.error}
    return said | {"seconds": x.seconds} | kept


def saved_lookups(record: TeamRecord) -> list[Lookup]:
    """The findings of a recorded run, to write its answer again in another way without looking anything up."""
    out = []
    for x in record.lookups:
        run = ResearchResult(
            None, len(x["tools"]), x["steps"], x["error"], None, x["tools"], x["tokens"], x["messages"]
        )
        out.append(Lookup(x["subject"], x["request"], x["answer"], x["figures"], x["error"], x["seconds"], run))
    return out


Asker = Callable[[Team, ResearchContext, str], TeamResult]


def run_arm(
    tasks: Sequence[ResearchTask],
    ask: Asker,
    team: Team,
    context_for: Callable[[ResearchTask], ResearchContext],
    name: str,
    calls_for: Callable[[ResearchTask], int],
    workers: int = 8,
    on_done: Callable[[TeamRecord], None] | None = None,
) -> list[TeamRecord]:
    """Every task with one way of working, `workers` questions at a time. `calls_for` sets each question's budget."""
    from tradeassist.research.tools import Budget

    def one(task: ResearchTask) -> TeamRecord:
        ctx, began = context_for(task), time.monotonic()
        ctx.budget = Budget(calls_for(task))
        r = ask(team, ctx, task.question)
        record = TeamRecord(
            task.task_id,
            task.source,
            task.qtype,
            name,
            r.final or r.lead[-1].text or "",
            r.final is not None,
            r.error,
            sum(x.tool_calls for x in r.runs),
            sum(x.steps for x in r.runs),
            [t for x in r.runs for t in x.tools],
            r.tokens,
            round(time.monotonic() - began, 2),
            [m for x in r.lead for m in x.messages],
            r.calls,
            r.prompt_tokens,
            r.fresh_tokens,
            r.longest_prompt,
            r.plan,
            [_lookup_row(x) for x in r.lookups],
        )
        if on_done:
            on_done(record)
        return record

    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(one, tasks))


def _agreement(a: str, b: str) -> float:
    """How far two answers give the same numbers: the share of each one's numbers the other has, averaged."""
    x, y = extract_numbers(a), extract_numbers(b)
    if not x or not y:
        return float(bool(a.strip()) and a.strip() == b.strip())
    found = [sum(any(_matches(k, g, 0.01) for g in have) for k in want) / len(want) for want, have in ((x, y), (y, x))]
    return sum(found) / 2


def most_agreed(answers: Sequence[str]) -> int:
    """The index of the answer the others agree with most, decided by code and without the right answer. Several runs of one
    agent are the plain way to spend more tokens on a question; an empty answer never wins over a written one."""
    scores = [
        (bool(a.strip()), sum(_agreement(a, b) for j, b in enumerate(answers) if j != i)) for i, a in enumerate(answers)
    ]
    return max(range(len(answers)), key=lambda i: scores[i])


def where_it_went_wrong(item: PartsTask, record: TeamRecord) -> dict[str, str]:
    """For each company of a wide question a team answered: right, or the first place its figure was lost."""
    final = grade_parts(item, record.answer).right
    out = {}
    for part, figure in item.truth.items():
        name = re.compile(rf"(?<![A-Za-z]){re.escape(part)}(?![A-Za-z])")
        about = [x for x in record.lookups if name.search(f"{x['subject']} {x['request']}")]
        said = [" ".join([x["answer"], *(f["value"] for f in x["figures"])]) for x in about if not x["error"]]
        alone = PartsTask(ResearchTask("", "", "", item.task.as_of, "", "", tickers=(part,)), {part: figure})
        if final[part]:
            out[part] = "right"
        elif not about:
            out[part] = "never handed out"
        elif not said:
            out[part] = "lookup did not finish"
        elif any(grade_parts(alone, text).all_right for text in said):
            out[part] = "lost in the write-up"
        else:
            out[part] = "wrong in the lookup"
    return out
