"""Running research tasks in parallel and grading them per source.

Tasks run on a thread pool against one model server (vLLM batches the concurrent requests); each worker
gets its own context from `context_for`, which should open its own read-only corpus connection. Grading
depends on the source:

| Source | Reference | Grade | Correct when |
|---|---|---|---|
| nemotron-rl, xbrl | a reference answer | share of its key numbers found (`numeric_match`) | all found |
| vals | rubric criteria | judged points over total | every must-pass criterion passes |
| snorkel | none | a judge reads filing passages | the judge says CORRECT |

An empty answer scores zero without calling a judge.
"""

from __future__ import annotations

import math
import re
import threading
import time
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from tradeassist.research.datasets import ResearchTask, SnorkelRecord
from tradeassist.research.grade import ChatCorrectnessJudge, RubricJudge, numeric_match
from tradeassist.research.graph import run_task
from tradeassist.research.retrieve import ResearchIndex
from tradeassist.research.store import CorpusStore
from tradeassist.research.tools import ResearchContext

ARCHIVE = re.compile(r"/Archives/edgar/data/0*(\d+)/(\d{18})/([^?#\s]+)")
NUMERIC_SOURCES = {"nemotron-rl", "xbrl"}


@dataclass(frozen=True)
class RunRecord:
    task_id: str
    source: str
    qtype: str
    model: str
    answer: str  # the submitted answer, or the last text when the model did not submit
    submitted: bool
    error: str | None
    tool_calls: int
    steps: int
    tools: list[str] = field(default_factory=list)
    tokens: int = 0
    seconds: float = 0.0
    messages: list[dict[str, Any]] = field(default_factory=list)  # the whole conversation, chat format


class SerialEmbedder:
    """Lets worker threads share one GPU embedder: one encode call at a time."""

    def __init__(self, inner: Any) -> None:
        self.inner = inner
        self._lock = threading.Lock()

    def encode(self, texts: list[str], is_query: bool = False) -> np.ndarray:
        with self._lock:
            vectors: np.ndarray = self.inner.encode(texts, is_query=is_query)
            return vectors


def run_tasks(
    tasks: Sequence[ResearchTask],
    graph: Any,
    context_for: Callable[[ResearchTask], ResearchContext],
    model_name: str,
    workers: int = 8,
    max_steps: int = 24,
    on_done: Callable[[RunRecord], None] | None = None,
) -> list[RunRecord]:
    def one(task: ResearchTask) -> RunRecord:
        began = time.monotonic()
        result = run_task(graph, context_for(task), task.question, max_steps=max_steps)
        record = RunRecord(
            task.task_id,
            task.source,
            task.qtype,
            model_name,
            result.final or result.text or "",
            result.final is not None,
            result.error,
            result.tool_calls,
            result.steps,
            result.tools,
            result.tokens,
            round(time.monotonic() - began, 2),
            result.messages,
        )
        if on_done:
            on_done(record)
        return record

    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(one, tasks))


def archive_url(link: str) -> str | None:
    """EDGAR viewer links ("/ix?doc=/Archives/...") to the plain archive URL the corpus stores."""
    match = ARCHIVE.search(link)
    if match is None:
        return None
    return f"https://www.sec.gov/Archives/edgar/data/{int(match.group(1))}/{match.group(2)}/{match.group(3)}"


@dataclass(frozen=True)
class SnorkelItem:
    task_id: str
    record: SnorkelRecord


def snorkel_tasks(records: Sequence[SnorkelRecord], store: CorpusStore) -> tuple[list[ResearchTask], list[SnorkelItem]]:
    """One task per (filing, question), naming the company and filing the dataset's prompt supplied; every
    expert-labeled record is kept with its task id for judge calibration. Filings missing from the corpus are
    skipped."""
    tasks: dict[tuple[str, str], ResearchTask] = {}
    items = []
    for rec in records:
        url = archive_url(rec.filing_url)
        ref = store.filing_by_url(url) if url else None
        if ref is None:
            continue
        key = (ref.accession, rec.question)
        if key not in tasks:
            period = f" (fiscal year ended {ref.report_date.isoformat()})" if ref.report_date else ""
            tasks[key] = ResearchTask(
                task_id=f"snorkel:{ref.accession}:{len(tasks)}",
                source="snorkel",
                question=f"For {ref.ticker}, based on its 10-K filed {ref.filed.isoformat()}{period}: {rec.question}",
                as_of=ref.filed,
                expected="",
                qtype="snorkel",
                tickers=(ref.ticker,),
            )
        items.append(SnorkelItem(tasks[key].task_id, rec))
    return list(tasks.values()), items


def evidence_for(store: CorpusStore, embedder: Any, accession: str, query: str, k: int = 8) -> list[str]:
    chunks = store.chunks(accessions=[accession])
    if not chunks:
        return []
    hits = ResearchIndex(chunks, embedder).search(query, tenant="public", k=k)
    return [f"[{i}] {c.text}" for i, (c, _) in enumerate(hits, 1)]


def grade(
    task: ResearchTask,
    record: RunRecord,
    rubric_judge: RubricJudge | None = None,
    correctness_judge: ChatCorrectnessJudge | None = None,
    evidence: Mapping[str, Sequence[str]] | None = None,
) -> dict[str, Any]:
    out: dict[str, Any] = {"task_id": task.task_id, "model": record.model}
    answer = record.answer.strip()
    if not answer:
        return out | {"score": 0.0, "correct": False}
    if task.source in NUMERIC_SOURCES:
        score = numeric_match(task.expected, answer)
        score = 0.0 if math.isnan(score) else score
        return out | {"score": score, "correct": score == 1.0}
    if task.source == "vals":
        if rubric_judge is None or not task.rubric:
            raise ValueError("vals tasks need a rubric judge")
        rubric = rubric_judge.score(task.question, answer, task.rubric)
        return out | {"score": rubric.share, "correct": rubric.must_pass_ok, "verdicts": rubric.verdicts}
    if task.source == "snorkel":
        if correctness_judge is None or evidence is None:
            raise ValueError("snorkel tasks need a correctness judge and evidence")
        ok = correctness_judge.judge(task.question, evidence.get(task.task_id, []), answer)
        return out | {"score": float(ok), "correct": ok}
    raise ValueError(f"no grader for source {task.source!r}")
