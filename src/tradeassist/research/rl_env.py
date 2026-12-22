"""The research tools as a reinforcement-learning environment, and which tasks are worth training on.

`ResearchEnv` follows the contract of TRL's `environment_factory`: `reset` receives one dataset row, every other public
method is a tool, and `get_reward` scores the finished episode. The methods call the same tool functions the agent graph
uses, so training and serving see the same results, the same point-in-time rule and the same error text.

The reward is the code grade and nothing else: 1 when an answer was submitted and all its key numbers match the
reference, 0 otherwise. Repeated calls and running out of turns are counted for monitoring but not penalized, because a
penalty would be one more thing the policy could optimize instead of the answer.

The tools alone do not make an episode the same as a served run. `ServingEpisodes` adds the rest: the tool descriptions
the served model reads, and an end at the submission. Without them (and with a completion limit that cut long but correct
runs) the same model on the same tasks submitted 75% of its training episodes, against 100% when served.

GRPO learns from differences inside a group of attempts at the same task. A task the model always solves, or never
solves, gives every attempt the same reward and no gradient; `signal_tasks` keeps the ones in between.
"""

from __future__ import annotations

import asyncio
import json
import threading
from collections.abc import Callable, Mapping, Sequence
from datetime import date
from types import SimpleNamespace
from typing import Any

from langchain_core.messages import ToolMessage
from langchain_core.tools import BaseTool
from langchain_core.utils.function_calling import convert_to_openai_tool
from langgraph.prebuilt.tool_node import TOOL_CALL_ERROR_TEMPLATE
from langgraph.types import Command

from tradeassist.research import tools as research_tools
from tradeassist.research.grade import numeric_match
from tradeassist.research.graph import REPEAT_NOTE
from tradeassist.research.tools import RESEARCH_TOOLS, ResearchContext

SUBMITTED = "Final result submitted."
# what the agent graph sends the model
SERVING_TOOLS: list[dict[str, Any]] = [convert_to_openai_tool(tool) for tool in RESEARCH_TOOLS]


class ResearchEnv:
    """One episode of a research task. Build it with `research_env_factory`."""

    def __init__(self, context_for: Callable[[date], ResearchContext]) -> None:
        self._context_for = context_for
        self._lock = threading.Lock()  # one turn can call several tools; they share this episode's database connection
        self._start(None, "")

    def _start(self, context: ResearchContext | None, expected: str) -> None:
        self._context = context
        self._expected = expected
        self._docs: dict[str, str] = {}
        self._final: str | None = None
        self._calls: list[str] = []

    def reset(self, **row: Any) -> None:
        """Start a task: the row needs `as_of` (YYYY-MM-DD) and `expected`, the reference answer."""
        self._start(self._context_for(date.fromisoformat(row["as_of"])), row["expected"])

    def get_reward(self) -> float:
        if not self._final:
            return 0.0
        return float(numeric_match(self._expected, self._final) == 1.0)

    def _stats(self) -> dict[str, float]:
        """For monitoring only: these numbers never enter the reward."""
        repeated = len(self._calls) - len(set(self._calls))
        return {"calls": len(self._calls), "repeated_calls": repeated, "submitted": float(self._final is not None)}

    async def _call(self, tool: BaseTool, **arguments: Any) -> str:
        call = json.dumps([tool.name, arguments], sort_keys=True, default=str)
        self._calls.append(call)
        n = self._calls.count(call)
        reply = await asyncio.to_thread(self._run, tool, arguments)  # retrieval and DuckDB block; run them side by side
        return REPEAT_NOTE.format(n=n) + reply if n > 1 else reply  # as in the agent graph

    def _run(self, tool: BaseTool, arguments: dict[str, Any]) -> str:
        runtime = SimpleNamespace(context=self._context, state={"docs": self._docs}, tool_call_id="rl")
        function: Callable[..., Any] = tool.func  # type: ignore[attr-defined]
        if tool.name != "calculate":
            arguments = {**arguments, "runtime": runtime}
        try:
            with self._lock:
                result = function(**arguments)
        except Exception as err:  # the agent graph answers a failed call with this text too, and the run goes on
            return TOOL_CALL_ERROR_TEMPLATE.format(error=repr(err))
        if not isinstance(result, Command):
            return str(result)
        update: dict[str, Any] = dict(result.update or {})
        self._docs.update(update.get("docs", {}))
        self._final = update.get("final", self._final)
        message = update["messages"][0]
        assert isinstance(message, ToolMessage)
        return str(message.content)

    async def sec_filing_search(
        self,
        ticker: str,
        form_types: list[str] | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> str:
        """Search SEC EDGAR for a company's filings by stock ticker. Returns filing metadata, newest first: filing_url,
        form, filing date and report date (not the filing text). The dates filter by filing date, and a 10-K is filed
        one to three months after its fiscal year ends.

        Args:
            ticker: The stock ticker.
            form_types: Only these forms, e.g. ['10-K'].
            start_date: Earliest filing date, YYYY-MM-DD.
            end_date: Latest filing date, YYYY-MM-DD.
        """
        return await self._call(
            research_tools.sec_filing_search,
            ticker=ticker,
            form_types=form_types,
            start_date=start_date,
            end_date=end_date,
        )

    async def parse_html_page(self, url: str, key: str) -> str:
        """Fetch a filing by URL, parse it to plain text and save it in this conversation's data storage under `key`.
        Returns the document length and its sections with character ranges, for use with retrieve_information.

        Args:
            url: The filing URL from sec_filing_search.
            key: The storage key to save the document under.
        """
        return await self._call(research_tools.parse_html_page, url=url, key=key)

    async def retrieve_information(
        self, prompt: str, input_character_ranges: list[dict[str, Any]] | None = None
    ) -> str:
        """Answer a prompt from documents saved with parse_html_page. The prompt MUST name at least one storage key as
        {{key_name}}, e.g. 'What was the effective tax rate in 2023? {{lw_10k}}'.

        Args:
            prompt: The question, naming the stored documents as {{key_name}}.
            input_character_ranges: Objects with 'key', 'start' and 'end' to use only part of a document.
        """
        return await self._call(
            research_tools.retrieve_information, prompt=prompt, input_character_ranges=input_character_ranges
        )

    async def get_financial_fact(self, ticker: str, concept: str, annual: bool = True) -> str:
        """Look up a reported XBRL financial value for a company, by tag (e.g. 'Revenues', 'NetIncomeLoss') or by a
        phrase (e.g. 'net income'). Returns recent periods as the latest filing by the current date reports them, with
        filing dates and accession numbers.

        Args:
            ticker: The stock ticker.
            concept: An XBRL tag or a phrase.
            annual: True for annual values, False for quarterly ones.
        """
        return await self._call(research_tools.get_financial_fact, ticker=ticker, concept=concept, annual=annual)

    async def calculate(self, expression: str) -> str:
        """Evaluate an arithmetic expression, e.g. '(772.9 + 460.6) / 2' or 'round((18.2 - 26.3) * 100)'.
        Allowed: numbers, + - * / // % **, parentheses, abs, round, min, max, sum, sqrt, log, exp.

        Args:
            expression: The expression to evaluate.
        """
        return await self._call(research_tools.calculate, expression=expression)

    async def submit_final_result(self, final_result: str) -> str:
        """Submit the final answer, with reasoning, calculations and sources. The user sees only what is submitted.

        Args:
            final_result: The final answer.
        """
        return await self._call(research_tools.submit_final_result, final_result=final_result)


class ServingEpisodes:
    """Mixed into TRL's GRPOTrainer: `class Trainer(ServingEpisodes, GRPOTrainer)`. Written for TRL 1.20, whose two
    private names it uses; `environment_factory` has no public setting for either.

    - TRL describes the tools from the environment's method signatures and docstrings. The words differ from the ones the
      model was fine-tuned with and is served with, so the served descriptions replace them. The methods still run.
    - TRL goes on until the model stops calling tools. The agent graph ends at the submission, and so do the fine-tuning
      examples, so the model never learned what to do afterwards and keeps calling. An accepted submission ends the
      episode the way TRL ends one whose next tool result does not fit: the sample leaves the loop as it stands.
    """

    max_completion_length: int
    _env_tools: dict[str | None, list[Any]]

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._env_tools = dict.fromkeys(self._env_tools, SERVING_TOOLS)

    def _get_tool_suffix_ids(self, tool_messages: list[dict[str, Any]]) -> list[int]:
        if any(m["name"] == "submit_final_result" and SUBMITTED in str(m["content"]) for m in tool_messages):
            return [0] * (self.max_completion_length + 1)
        suffix: list[int] = super()._get_tool_suffix_ids(tool_messages)  # type: ignore[misc]
        return suffix


def research_env_factory(context_for: Callable[[date], ResearchContext]) -> Callable[[], ResearchEnv]:
    """A no-argument factory, as TRL wants it; `context_for` opens the corpus as of a date."""
    return lambda: ResearchEnv(context_for)


def signal_tasks(attempts: Mapping[str, Sequence[bool]]) -> list[str]:
    """Task ids solved in some attempts but not all, the least certain (closest to half) first."""
    rates = {task: sum(results) / len(results) for task, results in attempts.items() if results}
    return sorted((t for t, r in rates.items() if 0 < r < 1), key=lambda t: (abs(rates[t] - 0.5), t))
