"""The research agent: the model calls tools until it submits an answer with `submit_final_result`.

The system prompt follows the public finance-agent harness (answer as of a given date, use the tools,
show calculations, cite sources, submit through the tool), so results on public tasks are comparable in
spirit. A step budget ends runs that never submit; a plain-text reply without submitting is recorded as
"no_submit" rather than counted as an answer.

Two things in the harness keep a run from dying for reasons that have nothing to do with the question; both come from
reading the failures of a 4B student (version 1 of this harness, 305 tasks). An exact repeat of an earlier call gets its
result with a note in front, because at temperature 0 the same reply leads to the same call until the budget is gone.
And a model that answers in plain text is reminded, once, to submit.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Annotated, Any, Literal, TypedDict

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import (
    AIMessage,
    AnyMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
    convert_to_openai_messages,
)
from langchain_core.tools import BaseTool
from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langgraph.prebuilt.tool_node import ToolCallRequest
from langgraph.runtime import Runtime
from langgraph.types import Command

from tradeassist.research.tools import RESEARCH_TOOLS, BudgetSpent, ResearchContext
from tradeassist.tracing import task_span

SYSTEM_PROMPT = """You are a financial research agent. Answer the question using the tools provided.
You cannot ask the user for clarification; answer only from the information you find.
Answer as if the current date is {as_of}; filings after that date do not exist yet.
Find filings with sec_filing_search, save one with parse_html_page under a key, and read it with
retrieve_information (name the key as {{{{key}}}} in the prompt). get_financial_fact returns reported XBRL values
and calculate does arithmetic. Show the steps and calculations behind any number, give percentages to two
decimal places without rounding intermediate steps, and list the sources (filing URLs) you used.
When you have the answer, call submit_final_result with it; nothing else reaches the user."""


HARNESS_VERSION = "2"
# Version 1 had no repeat note and no reminder; retrieve_information without a key only stated the rule; calculate
# refused round(x, 2); an unknown fact name got no suggestions; the search tool did not say its dates are filing dates
# and answered a search without results with an empty list.
REPEAT_NOTE = (
    "Note: you have made this exact call {n} times and the result does not change. Use what you have, change the "
    "arguments, or submit your answer.\n"
)
SUBMIT_REMINDER = (
    "Your answer reaches the user only through submit_final_result. Call it now with your complete final answer."
)


def _merge_docs(old: dict[str, str] | None, new: dict[str, str] | None) -> dict[str, str]:
    return {**(old or {}), **(new or {})}


def _keep_final(old: str | None, new: str | None) -> str | None:
    return new if new is not None else old


class ResearchState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    docs: Annotated[dict[str, str], _merge_docs]
    final: Annotated[str | None, _keep_final]
    reminded: bool
    limit: int  # model calls this run may make


@dataclass(frozen=True)
class ResearchResult:
    final: str | None
    tool_calls: int
    steps: int
    error: str | None
    text: str | None = None  # the last assistant text, kept when the model ended with words and without submitting
    tools: list[str] = field(default_factory=list)  # tool names in call order
    tokens: int = 0  # prompt plus completion tokens over all model calls, when the server reports them
    messages: list[dict[str, Any]] = field(default_factory=list)  # the conversation in OpenAI chat format
    prompt_tokens: int = 0  # the part of `tokens` that was sent rather than written
    longest_prompt: int = 0  # the most one call had to read


def _note_repeats(
    request: ToolCallRequest, execute: Callable[[ToolCallRequest], ToolMessage | Command[Any]]
) -> ToolMessage | Command[Any]:
    """Run the tool call; when the run has made the same call before, say so in front of the result."""
    result = execute(request)
    call = request.tool_call
    n = sum(
        c["name"] == call["name"] and c["args"] == call["args"]
        for m in request.state["messages"]
        if isinstance(m, AIMessage)
        for c in m.tool_calls
    )
    if n > 1:
        update = result.update if isinstance(result, Command) else None
        for message in (update or {}).get("messages", []) if isinstance(update, dict) else [result]:
            if isinstance(message, ToolMessage):
                message.content = REPEAT_NOTE.format(n=n) + str(message.content)
    return result


TRIMMED = "[older tool result removed to save space; call the tool again if you need it]"


def trim_tool_results(messages: list[AnyMessage], last: int, keep: int = 0) -> list[AnyMessage]:
    """The conversation with only the `last` newest tool results in full; older ones keep their first `keep` characters.

    The calls themselves stay, and every call keeps an answer, because chat APIs reject a tool call without one. A
    result that the note would make longer is left alone. The input is not changed.
    """
    results = [i for i, m in enumerate(messages) if isinstance(m, ToolMessage)]
    older = set(results[: max(0, len(results) - last)])
    out: list[AnyMessage] = []
    for i, message in enumerate(messages):
        if i in older:
            text = str(message.content)
            head = text[:keep].rstrip()
            short = f"{head}\n{TRIMMED}" if head else TRIMMED
            if len(short) < len(text):
                message = message.model_copy(update={"content": short})
        out.append(message)
    return out


def build_research_graph(
    model: BaseChatModel,
    checkpointer: Any = None,
    view: Callable[[list[AnyMessage]], list[AnyMessage]] | None = None,
    tools: Sequence[BaseTool] = RESEARCH_TOOLS,
    prompt: str = SYSTEM_PROMPT,
    reminder: str = SUBMIT_REMINDER,
    last_call: str | None = None,
) -> Any:
    """`view` decides what the model is shown at each step, for example trimmed tool results. The state, and so the
    record of the run, keeps every message in full. Other `tools` and another `prompt` make a member of a team; one of
    the tools has to set `final`, which ends the run. `last_call` is said to the model when it has one call left, so that
    it hands in what it has instead of being cut off."""
    bound = model.bind_tools(tools)

    def agent(state: ResearchState, runtime: Runtime[ResearchContext]) -> dict[str, Any]:
        budget, keep = runtime.context.budget, runtime.context.keep_back
        left = state["limit"] - _steps(state["messages"])
        if budget is not None:
            left = min(left, budget.left(keep))
            budget.take(keep)
        system = SystemMessage(prompt.format(as_of=runtime.context.as_of.isoformat()))
        shown = view(state["messages"]) if view else state["messages"]
        said = [HumanMessage(last_call)] if last_call and left <= 1 else []
        return {"messages": [*said, bound.invoke([system, *shown, *said])]}

    def after_agent(state: ResearchState) -> str:
        last = state["messages"][-1]
        if isinstance(last, AIMessage) and last.tool_calls:
            return "tools"
        return END if state.get("reminded") else "remind"

    def remind(state: ResearchState) -> dict[str, Any]:
        return {"messages": [HumanMessage(reminder)], "reminded": True}

    def after_tools(state: ResearchState) -> str:
        return END if state.get("final") else "agent"

    graph = StateGraph(ResearchState, context_schema=ResearchContext)
    graph.add_node("agent", agent)
    graph.add_node("tools", ToolNode(tools, handle_tool_errors=True, wrap_tool_call=_note_repeats))
    graph.add_node("remind", remind)
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", after_agent, ["tools", "remind", END])
    graph.add_edge("remind", "agent")
    graph.add_conditional_edges("tools", after_tools, ["agent", END])
    return graph.compile(checkpointer=checkpointer)


def run_task(
    graph: Any, ctx: ResearchContext, question: str, max_steps: int = 24, prompt: str = SYSTEM_PROMPT
) -> ResearchResult:
    """Run one task. Each agent step and each tool step counts towards `max_steps` agent turns. `prompt` is the one the
    graph was built with, for the record of the conversation."""
    state: ResearchState = {
        "messages": [HumanMessage(question)],
        "docs": {},
        "final": None,
        "reminded": False,
        "limit": max_steps,
    }
    messages: list[AnyMessage] = []
    final: str | None = None
    error: str | None = None
    inputs = {"question": question, "as_of": ctx.as_of.isoformat()}
    with task_span("research task", inputs, tags={"tenant": ctx.tenant, "harness": HARNESS_VERSION}) as record:
        try:
            for update in graph.stream(
                state, context=ctx, config={"recursion_limit": 2 * max_steps + 1}, stream_mode="values"
            ):
                messages = update["messages"]
                final = update.get("final")
        except GraphRecursionError:
            error = "step_limit"
        except BudgetSpent:
            error = "budget"
        except Exception as err:  # a model or server failure (context overflow, timeout) ends this task, not the batch
            error = f"model_error: {type(err).__name__}: {str(err)[:200]}"
        record({"final": final, "error": error})
    if error is None and not final:
        error = "no_submit"
    last = next((m for m in reversed(messages) if isinstance(m, AIMessage)), None)
    in_words = last is not None and not last.tool_calls and error in ("no_submit", "step_limit", "budget")
    text = str(last.content) if last is not None and in_words else None
    return ResearchResult(
        final if error is None else None,
        _tool_calls(messages),
        _steps(messages),
        error,
        text,
        [str(m.name) for m in messages if isinstance(m, ToolMessage)],
        sum(_tokens(m) for m in messages if isinstance(m, AIMessage)),
        _chat(ctx, messages, prompt),
        sum(prompts := [_tokens(m, "input_tokens") for m in messages if isinstance(m, AIMessage)]),
        max(prompts, default=0),
    )


def _chat(ctx: ResearchContext, messages: list[AnyMessage], prompt: str) -> list[dict[str, Any]]:
    """The run as the model saw it, system prompt first, for training data and audits."""
    system = SystemMessage(prompt.format(as_of=ctx.as_of.isoformat()))
    return list(convert_to_openai_messages([system, *messages]))


def _tool_calls(messages: list[AnyMessage]) -> int:
    return sum(isinstance(m, ToolMessage) for m in messages)


def _steps(messages: list[AnyMessage]) -> int:
    return sum(isinstance(m, AIMessage) for m in messages)


def _tokens(message: AIMessage, kind: Literal["total_tokens", "input_tokens"] = "total_tokens") -> int:
    usage = message.usage_metadata
    return int(usage[kind]) if usage else 0
