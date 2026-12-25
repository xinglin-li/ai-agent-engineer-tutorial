"""Give saved runs a second opinion: a judge model reads each answer next to the task's reference answer.

Usage (on a GPU with 24 GB or more free):
    python scripts/judge_runs.py --data /content/tradeassist-sim-data --out FILE.jsonl NAME=RUNS.jsonl [NAME=RUNS.jsonl ...]

Code grades the numbers and cannot see that a right number stands for the wrong thing. The judge covers that. Only the
NVIDIA tasks are read, because the reference of an XBRL question holds nothing but its result. Same judge, prompt and
settings as notebook 14, so the verdicts can sit in one table. Each line of FILE names the judge and its revision.
`--judge` puts another model in the same seat, for example a smaller one on a smaller GPU. `--answers` also writes the
answers that were judged into one file; notebook 19 shows them to other judges.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import time
import urllib.request
from collections.abc import Mapping
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from tradeassist.models import vllm_chat_model
from tradeassist.research.datasets import ResearchTask, load_nemotron_rl
from tradeassist.research.grade import REFERENCE_PROMPT, ChatCorrectnessJudge

JUDGE = "google/gemma-4-31B-it-qat-w4a16-ct"
URL = "http://localhost:8000"


def known_runs(tasks: Mapping[str, ResearchTask], path: Path) -> list[dict[str, Any]]:
    """The runs on a known task, in the order of the file."""
    with open(path, encoding="utf-8") as f:
        return [r for r in map(json.loads, f) if r["task_id"] in tasks]


def kept_answers(name: str, tasks: Mapping[str, ResearchTask], path: Path) -> list[dict[str, Any]]:
    """What a judge is shown of each run, without the steps that led there."""
    return [{"run": name, **{k: r[k] for k in ("task_id", "submitted", "answer")}} for r in known_runs(tasks, path)]


def judge_file(
    judge: ChatCorrectnessJudge, tasks: Mapping[str, ResearchTask], path: Path, workers: int = 32
) -> list[dict[str, Any]]:
    """One row per run on a known task, in the order of the file."""

    def read(run: dict[str, Any]) -> dict[str, Any]:
        task = tasks[run["task_id"]]
        ok, reply = judge.read(task.question, [task.expected], run["answer"] or "")
        return {"task_id": run["task_id"], "submitted": run["submitted"], "judge": ok, "judge_reply": reply}

    with ThreadPoolExecutor(workers) as ex:
        return list(ex.map(read, known_runs(tasks, path)))


def serve_command(judge: str = JUDGE, memory: float = 0.90) -> list[str]:
    limits = ["--limit-mm-per-prompt", json.dumps({"image": 0, "video": 0, "audio": 0})]
    return ["vllm", "serve", judge, "--max-model-len", "16384", "--gpu-memory-utilization", f"{memory:.2f}", *limits]


def serve(log: Path, judge: str = JUDGE, memory: float = 0.90, timeout_s: float = 1500) -> subprocess.Popen[bytes]:
    with open(log, "wb") as out:
        server = subprocess.Popen(serve_command(judge, memory), stdout=out, stderr=subprocess.STDOUT)
    start = time.time()
    while True:
        try:
            urllib.request.urlopen(f"{URL}/health", timeout=2)
            return server
        except OSError:
            if server.poll() is not None or time.time() - start > timeout_s:
                server.kill()
                raise RuntimeError(f"the judge did not start, see {log}") from None
            time.sleep(5)


def main() -> int:
    from huggingface_hub import snapshot_download

    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--answers", type=Path, help="also write the judged answers into this file")
    parser.add_argument("--judge", default=JUDGE)
    parser.add_argument("--memory", type=float, default=0.90, help="share of the GPU the server may take")
    parser.add_argument("--workers", type=int, default=32)
    parser.add_argument("runs", nargs="+", metavar="NAME=FILE")
    args = parser.parse_args()
    files = {name: Path(path) for name, _, path in (r.partition("=") for r in args.runs)}
    if missing := [str(p) for p in files.values() if not p.is_file()]:
        parser.error(f"no such file: {', '.join(missing)}")
    source = args.data / "raw" / "finance-agents" / "nemotron-rl-finance" / "train.jsonl"
    tasks = {t.task_id: t for t in load_nemotron_rl(source, difficulty="all")}
    if args.answers:
        with open(args.answers, "w", encoding="utf-8", newline="\n") as f:
            f.writelines(
                json.dumps(row) + "\n" for name, path in files.items() for row in kept_answers(name, tasks, path)
            )
    server = serve(args.out.with_suffix(".vllm.log"), args.judge, args.memory)
    try:
        revision = Path(snapshot_download(args.judge, allow_patterns=["config.json"])).name
        judge = ChatCorrectnessJudge(vllm_chat_model(f"{URL}/v1", model=args.judge, thinking=False), REFERENCE_PROMPT)
        with open(args.out, "w", encoding="utf-8", newline="\n") as f:
            for name, path in files.items():
                rows = judge_file(judge, tasks, path, args.workers)
                f.writelines(
                    json.dumps({"run": name, **row, "model": f"{args.judge}@{revision}"}) + "\n" for row in rows
                )
                print(f"{name}: {len(rows)} answers, {sum(r['judge'] for r in rows)} accepted")
    finally:
        server.terminate()
        try:
            server.wait(timeout=120)
        except subprocess.TimeoutExpired:
            server.kill()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
