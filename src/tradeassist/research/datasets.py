"""Public finance-agent datasets as research tasks, and a contamination check between them.

- NVIDIA Nemotron RL Agentic Finance: questions with reference answers, an as-of date and the pass@1 of a
  target model over four attempts. By default only "mixed" tasks (0 < pass@1 < 1) are kept: tasks a model
  always or never solves give a policy-gradient method no signal. The README does not name the model that
  wrote the reference answers, so they are used to grade answers, never as fine-tuning targets.
- Vals Finance Agent Benchmark v2.1 (public sample): questions graded with rubric criteria, each with a
  severity and an optional "must_pass" category.
- Snorkel finance reasoning: answers by several frontier models with expert correctness and completeness
  labels, used to calibrate an LLM judge. Some answers come from OpenAI models: evaluation only.

The NVIDIA questions were seeded from the earlier Vals benchmark, so evaluation questions are checked for
word n-gram overlap with training questions before results are trusted.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Literal

import pandas as pd

WORD = re.compile(r"[a-z0-9]+")


@dataclass(frozen=True)
class ResearchTask:
    task_id: str
    source: str
    question: str
    as_of: date
    expected: str
    qtype: str
    rubric: list[dict[str, Any]] | None = None
    difficulty: float | None = None
    tickers: tuple[str, ...] = ()  # companies the task is about, for splits by company


@dataclass(frozen=True)
class SnorkelRecord:
    record_id: str
    question: str
    company: str
    filing_url: str
    model: str
    answer: str
    correct: bool
    complete: bool
    correctness_rationale: str


def load_nemotron_rl(
    path: Path, qtypes: Sequence[str] | None = None, difficulty: Literal["mixed", "all"] = "mixed"
) -> list[ResearchTask]:
    tasks = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        pass1 = (row.get("difficulty_profile") or {}).get("pass@1")
        if difficulty == "mixed" and not (pass1 is not None and 0 < pass1 < 1):
            continue
        if qtypes and row.get("question_type") not in qtypes:
            continue
        tasks.append(
            ResearchTask(
                task_id=f"nemotron-rl:{row['uuid']}",
                source="nemotron-rl",
                question=row.get("question") or row["problem"],
                as_of=date.fromisoformat(row["current_date"]),
                expected=row["expected_answer"],
                qtype=row.get("question_type", ""),
                difficulty=pass1,
            )
        )
    return tasks


def load_vals(path: Path, as_of: date = date(2025, 12, 31)) -> list[ResearchTask]:
    """Vals v2.1 questions. They state their own periods; `as_of` only bounds which filings exist."""
    frame = pd.read_csv(path)
    tasks = []
    for i, row in frame.iterrows():
        rubric = [
            {
                "criterion": c["criteria"],
                "severity": float(c.get("modifiers", {}).get("severity", 1.0)),
                "must_pass": c.get("modifiers", {}).get("category") == "must_pass",
            }
            for c in json.loads(row["Rubric"])
        ]
        tasks.append(
            ResearchTask(f"vals:{i}", "vals", str(row["Question"]), as_of, "", str(row["Question Type"]), rubric)
        )
    return tasks


def load_snorkel(path: Path) -> list[SnorkelRecord]:
    frame = pd.read_parquet(path)
    records = []
    for _, row in frame.iterrows():
        question = re.sub(r"^\s*here is the question\s*:\s*", "", str(row["user_query"]), flags=re.IGNORECASE)
        records.append(
            SnorkelRecord(
                record_id=str(row["id"]),
                question=question.strip(),
                company=str(row["company"]),
                filing_url=str(row["company_10k_link"]),
                model=str(row["model"]),
                answer=str(row["answer"]),
                correct=bool(row["correctness"]),
                complete=bool(row["completeness"]),
                correctness_rationale=str(row["correctness_rationale"]),
            )
        )
    return records


def _ngrams(text: str, n: int) -> set[tuple[str, ...]]:
    words = WORD.findall(text.lower())
    if len(words) < n:
        return {tuple(words)} if words else set()
    return {tuple(words[i : i + n]) for i in range(len(words) - n + 1)}


@dataclass(frozen=True)
class OverlapReport:
    max_overlap: dict[str, float]  # eval id -> highest Jaccard similarity with any training question
    nearest: dict[str, int]  # eval id -> index of that training question
    flagged: list[str]  # eval ids above the threshold

    def share_flagged(self) -> float:
        return len(self.flagged) / max(1, len(self.max_overlap))


def decontaminate(train: Iterable[str], evals: dict[str, str], n: int = 4, threshold: float = 0.5) -> OverlapReport:
    """Word n-gram Jaccard between each evaluation question and its nearest training question.

    Questions are short (about 20 words), so the 8- to 13-gram windows used for whole documents miss a
    one-word paraphrase; 4-grams catch it while unrelated questions still share almost nothing.
    """
    index: dict[tuple[str, ...], list[int]] = defaultdict(list)
    train_grams = []
    for i, text in enumerate(train):
        grams = _ngrams(text, n)
        train_grams.append(grams)
        for g in grams:
            index[g].append(i)
    best: dict[str, float] = {}
    nearest: dict[str, int] = {}
    for eval_id, text in evals.items():
        grams = _ngrams(text, n)
        candidates = {i for g in grams for i in index.get(g, ())}
        score, arg = 0.0, -1
        for i in candidates:
            other = train_grams[i]
            jaccard = len(grams & other) / len(grams | other)
            if jaccard > score:
                score, arg = jaccard, i
        best[eval_id], nearest[eval_id] = score, arg
    flagged = sorted(e for e, s in best.items() if s > threshold)
    return OverlapReport(best, nearest, flagged)
