"""The RL environment behaves like the agent graph's tools, and rewards only a correct submission."""

import asyncio
import inspect
from datetime import date
from typing import Any

from langchain_core.utils.function_calling import convert_to_openai_tool
from test_research_tools import _store

from tradeassist.rag.dense import FakeEmbedder
from tradeassist.research.rl_env import (
    SERVING_TOOLS,
    SUBMITTED,
    ResearchEnv,
    ServingEpisodes,
    research_env_factory,
    signal_tasks,
)
from tradeassist.research.store import CorpusStore
from tradeassist.research.tools import RESEARCH_TOOLS, ResearchContext

ROW = {"as_of": "2025-12-01", "expected": "The effective tax rate was 15.5%.", "task_id": "t1"}


def _env(store: CorpusStore) -> ResearchEnv:
    return research_env_factory(
        lambda day: ResearchContext(tenant="public", as_of=day, store=store, embedder=FakeEmbedder())
    )()


def test_the_environment_offers_the_same_tools_with_the_same_parameters() -> None:
    methods = {n: m for n, m in inspect.getmembers(ResearchEnv, inspect.isfunction) if not n.startswith("_")}
    methods = {n: m for n, m in methods.items() if n not in {"reset", "get_reward"}}
    assert set(methods) == {t.name for t in RESEARCH_TOOLS}
    for tool in RESEARCH_TOOLS:
        schema = convert_to_openai_tool(tool)["function"]["parameters"]
        parameters = {n: p for n, p in inspect.signature(methods[tool.name]).parameters.items() if n != "self"}
        assert set(parameters) == set(schema["properties"])
        required = {n for n, p in parameters.items() if p.default is inspect.Parameter.empty}
        assert required == set(schema.get("required", []))
        doc = inspect.getdoc(methods[tool.name]) or ""  # dedented: Python 3.13 strips the indentation, 3.12 keeps it
        assert all(f"\n    {name}: " in doc for name in parameters)  # TRL builds the schema from "Args:"


def test_an_episode_reads_a_filing_and_is_rewarded_for_the_right_submission() -> None:
    async def episode(answer: str) -> tuple[float, dict[str, float]]:
        env = _env(_store())
        env.reset(**ROW)
        assert "https://sec/2025.htm" in await env.sec_filing_search("AAPL", form_types=["10-K"])
        assert '"key": "k"' in await env.parse_html_page("https://sec/2025.htm", "k")
        assert "15.5%" in await env.retrieve_information("What was the effective tax rate? {{k}}")
        assert await env.calculate("(1 + 2) * 3") == "9.0"
        assert env.get_reward() == 0.0  # nothing submitted yet
        assert await env.submit_final_result(answer) == SUBMITTED
        return env.get_reward(), env._stats()

    reward, stats = asyncio.run(episode("The effective tax rate was 15.5%."))
    assert reward == 1.0
    assert stats == {"calls": 5, "repeated_calls": 0, "submitted": 1.0}
    assert asyncio.run(episode("It was 14.5%."))[0] == 0.0


def test_errors_come_back_as_text_and_repeats_are_counted_but_not_punished() -> None:
    async def run() -> None:
        env = _env(_store())
        env.reset(**ROW)
        first = await env.retrieve_information("nothing saved yet")
        assert first.startswith("Error: ToolException(") and "Please fix your mistakes." in first
        again = await env.retrieve_information("nothing saved yet")
        assert again.startswith("Note: you have made this exact call 2 times") and again.endswith(first)
        await env.submit_final_result("The effective tax rate was 15.5%.")
        assert env._stats()["repeated_calls"] == 1
        assert env.get_reward() == 1.0

    asyncio.run(run())


def test_reset_clears_the_episode_and_moves_the_as_of_date() -> None:
    async def run() -> None:
        env = _env(_store())
        env.reset(**ROW)
        await env.parse_html_page("https://sec/2025.htm", "k")
        await env.submit_final_result("15.5%")
        env.reset(**{**ROW, "as_of": "2025-01-01"})
        assert env.get_reward() == 0.0 and env._docs == {}
        assert "https://sec/2025.htm" not in await env.sec_filing_search("AAPL")  # filed after the as-of date
        assert "https://sec/2024.htm" in await env.sec_filing_search("AAPL")

    asyncio.run(run())


def test_only_tasks_with_mixed_results_carry_a_signal() -> None:
    attempts = {
        "always": [True] * 4,
        "never": [False] * 4,
        "half": [True, False, True, False],
        "rare": [False, False, True, False],
        "none": [],
    }
    assert signal_tasks(attempts) == ["half", "rare"]
    assert date.fromisoformat(ROW["as_of"]) == date(2025, 12, 1)


class _Trainer:
    """The parts of TRL's GRPOTrainer (1.20) that `ServingEpisodes` relies on."""

    def __init__(self) -> None:
        self.max_completion_length = 100
        self._env_tools: dict[str | None, list[Any]] = {None: [ResearchEnv.calculate]}

    def _get_tool_suffix_ids(self, tool_messages: list[dict[str, Any]]) -> list[int]:
        return [7] * len(tool_messages)


class _ServingTrainer(ServingEpisodes, _Trainer):
    pass


def test_training_shows_the_model_the_tool_descriptions_it_is_served_with() -> None:
    assert _ServingTrainer()._env_tools == {None: SERVING_TOOLS}
    assert [convert_to_openai_tool(t) for t in RESEARCH_TOOLS] == SERVING_TOOLS


def test_an_accepted_submission_ends_the_training_episode() -> None:
    trainer = _ServingTrainer()

    def suffix(name: str, content: str) -> list[int]:
        return trainer._get_tool_suffix_ids([{"role": "tool", "name": name, "content": content}])

    assert suffix("calculate", "9.0") == [7]
    assert suffix("submit_final_result", "Error: ToolException('empty')") == [7]  # a refused submission goes on
    # TRL ends an episode, without adding the tool result, when the result would not fit the completion limit
    assert len(suffix("submit_final_result", SUBMITTED)) > trainer.max_completion_length
    assert len(suffix("submit_final_result", f"Note: twice.\n{SUBMITTED}")) > trainer.max_completion_length
