"""The second opinion on saved runs: known tasks only, in file order, and no call for an empty answer."""

import importlib.util
import json
from datetime import date
from pathlib import Path

from langchain_core.messages import AIMessage

from tradeassist.models import ScriptedChatModel
from tradeassist.research.datasets import ResearchTask
from tradeassist.research.grade import REFERENCE_PROMPT, ChatCorrectnessJudge

SCRIPT = Path(__file__).parents[1] / "scripts" / "judge_runs.py"


def test_each_known_run_gets_a_verdict(tmp_path: Path) -> None:
    spec = importlib.util.spec_from_file_location("judge_runs", SCRIPT)
    assert spec and spec.loader
    judge_runs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(judge_runs)
    day = date(2025, 4, 7)
    tasks = {i: ResearchTask(i, "nemotron-rl", "Q", day, "**4.6%**", "numeric") for i in ("a", "b", "c")}
    runs = [("a", "4.6%"), ("xbrl:1", "1"), ("b", ""), ("c", "5%")]
    path = tmp_path / "runs.jsonl"
    path.write_text("".join(json.dumps({"task_id": i, "answer": a, "submitted": bool(a)}) + "\n" for i, a in runs))
    model = ScriptedChatModel(responses=[AIMessage("CORRECT. Same."), AIMessage("INCORRECT. 5% is not 4.6%.")])
    rows = judge_runs.judge_file(ChatCorrectnessJudge(model, REFERENCE_PROMPT), tasks, path, workers=1)
    assert [(r["task_id"], r["submitted"], r["judge"]) for r in rows] == [
        ("a", True, True),
        ("b", False, False),
        ("c", True, False),
    ]


def test_the_judged_answers_can_be_kept_together(tmp_path: Path) -> None:
    """Notebook 19 shows the very same answers to other judges, so it needs them in one file."""
    spec = importlib.util.spec_from_file_location("judge_runs", SCRIPT)
    assert spec and spec.loader
    judge_runs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(judge_runs)
    tasks = {i: ResearchTask(i, "nemotron-rl", "Q", date(2025, 4, 7), "**4.6%**", "numeric") for i in ("a", "b")}
    path = tmp_path / "runs.jsonl"
    runs = [("a", "4.6%", True), ("xbrl:1", "1", True), ("b", "", False)]
    path.write_text(
        "".join(json.dumps({"task_id": i, "answer": a, "submitted": s, "steps": 3}) + "\n" for i, a, s in runs)
    )
    assert judge_runs.kept_answers("sft-h2", tasks, path) == [
        {"run": "sft-h2", "task_id": "a", "submitted": True, "answer": "4.6%"},
        {"run": "sft-h2", "task_id": "b", "submitted": False, "answer": ""},
    ]


def test_another_judge_can_take_over_with_its_own_settings() -> None:
    spec = importlib.util.spec_from_file_location("judge_runs", SCRIPT)
    assert spec and spec.loader
    judge_runs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(judge_runs)
    command = judge_runs.serve_command("google/gemma-4-12B-it-qat-w4a16-ct", 0.88)
    assert command[:3] == ["vllm", "serve", "google/gemma-4-12B-it-qat-w4a16-ct"]
    assert command[command.index("--gpu-memory-utilization") + 1] == "0.88"
    assert judge_runs.serve_command()[2] == judge_runs.JUDGE
