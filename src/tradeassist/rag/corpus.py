"""FinanceBench's open sample: 150 questions over 84 SEC filings, each with the page its answer comes from.

Evidence pages are 0-based (checked on 3M_2018_10K: page 59 matches the evidence text exactly; pages 58
and 60 share about a quarter of the words).
"""

from __future__ import annotations

import ast
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Evidence:
    doc_name: str
    page: int
    text: str
    full_page: str


@dataclass(frozen=True)
class Question:
    id: str
    company: str
    doc_name: str
    doc_type: str
    period: str
    question: str
    answer: str
    evidence: tuple[Evidence, ...]


def _evidence(raw: Any) -> tuple[Evidence, ...]:
    items = raw if isinstance(raw, list) else ast.literal_eval(raw)
    return tuple(
        Evidence(e["doc_name"], int(e["evidence_page_num"]), e["evidence_text"], e.get("evidence_text_full_page", ""))
        for e in items
    )


def load_questions(path: Path) -> list[Question]:
    questions = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        questions.append(
            Question(
                id=row["financebench_id"],
                company=row["company"],
                doc_name=row["doc_name"],
                doc_type=row["doc_type"],
                period=str(row["doc_period"]),
                question=row["question"],
                answer=row["answer"],
                evidence=_evidence(row["evidence"]),
            )
        )
    return questions


def doc_meta(questions: list[Question]) -> dict[str, dict[str, str]]:
    return {q.doc_name: {"company": q.company, "doc_type": q.doc_type, "period": q.period} for q in questions}
