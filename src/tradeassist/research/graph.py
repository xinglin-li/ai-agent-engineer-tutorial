"""The research agent: the model calls tools until it submits an answer with `submit_final_result`.

The system prompt follows the public finance-agent harness (answer as of a given date, use the tools,
show calculations, cite sources, submit through the tool), so results on public tasks are comparable in
spirit. A step budget ends runs that never submit; a plain-text reply without submitting is recorded as
"no_submit" rather than counted as an answer.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Annotated, Any, TypedDict

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import (
    AIMessage,
    AnyMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
    convert_to_openai_messages,
)
from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langgraph.runtime import Runtime

from tradeassist.research.tools import RESEARCH_TOOLS, ResearchContext
from tradeassist.tracing import task_span

SYSTEM_PROMPT = """You are a financial research agent. Answer the question using the tools provided.
You cannot ask the user for clarification; answer only from the information you find.
Answer as if the current date is {as_of}; filings after that date do not exist yet.
Find filings with sec_filing_search, save one with parse_html_page under a key, and read it with
retrieve_information (name the key as {{{{key}}}} in the prompt). get_financial_fact returns reported XBRL values
and calculate does arithmetic. Show the steps and calculations behind any number, give percentages to two
decimal places without rounding intermediate steps, and list the sources (filing URLs) you used.
When you have the answer, call submit_final_result with it; nothing else reaches the user."""


def _merge_docs(old: dict[str, str] | None, new: dict[str, str] | None) -> dict[str, str]:
    return {**(old or {}), **(new or {})}


def _keep_final(old: str | None, new: str | None) -> str | None:
    return new if new is not None else old


class ResearchState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    docs: Annotated[dict[str, str], _merge_docs]
    final: Annotated[str | None, _keep_final]


@dataclass(frozen=True)
class ResearchResult:
    final: str | None
    tool_calls: int
    steps: int
    error: str | None
    text: str | None = None  # the last assistant text, kept when the model answered without submitting
    tools: list[str] = field(default_factory=list)  # tool names in call order
    tokens: int = 0  # prompt plus completion tokens over all model calls, when the server reports them
    messages: list[dict[str, Any]] = field(default_factory=list)  # the conversation in OpenAI chat format


def build_research_graph(model: BaseChatModel, checkpointer: Any = None) -> Any:
    bound = model.bind_tools(RESEARCH_TOOLS)

    def agent(state: ResearchState, runtime: Runtime[ResearchContext]) -> dict[str, Any]:
        system = SystemMessage(SYSTEM_PROMPT.format(as_of=runtime.context.as_of.isoformat()))
        return {"messages": [bound.invoke([system, *state["messages"]])]}

    def after_agent(state: ResearchState) -> str:
        last = state["messages"][-1]
        return "tools" if isinstance(last, AIMessage) and last.tool_calls else END

    def after_tools(state: ResearchState) -> str:
        return END if state.get("final") else "agent"

    graph = StateGraph(ResearchState, context_schema=ResearchContext)
    graph.add_node("agent", agent)
    graph.add_node("tools", ToolNode(RESEARCH_TOOLS, handle_tool_errors=True))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", after_agent, ["tools", END])
    graph.add_conditional_edges("tools", after_tools, ["agent", END])
    return graph.compile(checkpointer=checkpointer)


def run_task(graph: Any, ctx: ResearchContext, question: str, max_steps: int = 24) -> ResearchResult:
    """Run one task. Each agent step and each tool step counts towards `max_steps` agent turns."""
    state: ResearchState = {"messages": [HumanMessage(question)], "docs": {}, "final": None}
    messages: list[AnyMessage] = []
    final: str | None = None
    error: str | None = None
    inputs = {"question": question, "as_of": ctx.as_of.isoformat()}
    with task_span("research task", inputs, tags={"tenant": ctx.tenant}) as record:
        try:
            for update in graph.stream(
                state, context=ctx, config={"recursion_limit": 2 * max_steps + 1}, stream_mode="values"
            ):
                messages = update["messages"]
                final = update.get("final")
        except GraphRecursionError:
            error = "step_limit"
        except Exception as err:  # a model or server failure (context overflow, timeout) ends this task, not the batch
            error = f"model_error: {type(err).__name__}: {str(err)[:200]}"
        record({"final": final, "error": error})
    if error is None and not final:
        error = "no_submit"
    last = messages[-1] if messages else None
    text = str(last.content) if isinstance(last, AIMessage) and error == "no_submit" else None
    return ResearchResult(
        final if error is None else None,
        _tool_calls(messages),
        _steps(messages),
        error,
        text,
        [str(m.name) for m in messages if isinstance(m, ToolMessage)],
        sum(_tokens(m) for m in messages if isinstance(m, AIMessage)),
        _chat(ctx, messages),
    )


def _chat(ctx: ResearchContext, messages: list[AnyMessage]) -> list[dict[str, Any]]:
    """The run as the model saw it, system prompt first, for training data and audits."""
    system = SystemMessage(SYSTEM_PROMPT.format(as_of=ctx.as_of.isoformat()))
    return list(convert_to_openai_messages([system, *messages]))


def _tool_calls(messages: list[AnyMessage]) -> int:
    return sum(isinstance(m, ToolMessage) for m in messages)


def _steps(messages: list[AnyMessage]) -> int:
    return sum(isinstance(m, AIMessage) for m in messages)


def _tokens(message: AIMessage) -> int:
    usage = message.usage_metadata
    return int(usage["total_tokens"]) if usage else 0
