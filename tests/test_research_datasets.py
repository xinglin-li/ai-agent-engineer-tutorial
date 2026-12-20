"""Public finance-agent datasets: loaders for NVIDIA RL tasks, Vals rubric questions and Snorkel expert labels,
and an n-gram overlap check between training and evaluation questions."""

import json
from pathlib import Path

import pandas as pd

from tradeassist.research.datasets import decontaminate, load_nemotron_rl, load_snorkel, load_vals


def _rl_row(i: int, question: str, pass1: float, qtype: str = "Numerical Reasoning") -> dict[str, object]:
    return {
        "uuid": f"u{i}",
        "problem": question,
        "question": question,
        "question_type": qtype,
        "current_date": "2025-04-07",
        "expected_answer": f"answer {i}",
        "generation": f"answer {i}",
        "difficulty_profile": {"pass@1": pass1, "n": 4},
    }


def test_nemotron_rl_keeps_mixed_difficulty_by_default(tmp_path: Path) -> None:
    path = tmp_path / "train.jsonl"
    rows = [_rl_row(0, "q0", 0.0), _rl_row(1, "q1", 0.5), _rl_row(2, "q2", 0.75, "Beat or Miss")]
    path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    mixed = load_nemotron_rl(path)
    assert [t.task_id for t in mixed] == ["nemotron-rl:u1", "nemotron-rl:u2"]
    assert mixed[0].as_of.isoformat() == "2025-04-07" and mixed[0].expected == "answer 1" and mixed[0].difficulty == 0.5
    assert len(load_nemotron_rl(path, difficulty="all")) == 3
    assert [t.qtype for t in load_nemotron_rl(path, qtypes=["Beat or Miss"])] == ["Beat or Miss"]


def test_vals_rubric_keeps_severity_and_must_pass(tmp_path: Path) -> None:
    rubric = [
        {
            "operator": "finance_agent_v2_operator",
            "criteria": "States revenue of $4.8B",
            "modifiers": {"severity": 2.0, "category": "must_pass"},
        },
        {"operator": "finance_agent_v2_operator", "criteria": "Mentions AI risk", "modifiers": {"severity": 1.0}},
    ]
    pd.DataFrame(
        [
            {
                "Question": "For NASDAQ:CRWD, what ...?",
                "Question Type": "Market Analysis",
                "Expert time (mins)": 60,
                "Rubric": json.dumps(rubric),
            }
        ]
    ).to_csv(tmp_path / "questions.csv", index=False)
    (task,) = load_vals(tmp_path / "questions.csv")
    assert task.source == "vals" and task.qtype == "Market Analysis"
    assert task.rubric == [
        {"criterion": "States revenue of $4.8B", "severity": 2.0, "must_pass": True},
        {"criterion": "Mentions AI risk", "severity": 1.0, "must_pass": False},
    ]


def test_snorkel_records(tmp_path: Path) -> None:
    pd.DataFrame(
        [
            {
                "id": 0,
                "model": "claude-opus-4-20250514",
                "user_query": "Here is the question : How big is X?",
                "system_prompt": "",
                "company": "at_t",
                "company_10k_link": "https://www.sec.gov/ix?doc=/Archives/edgar/data/1/2/t.htm",
                "answer": "4.6%",
                "correctness": True,
                "correctness_rationale": "matches",
                "completeness": False,
                "completeness_rationale": "misses Y",
                "trace": "[]",
            }
        ]
    ).to_parquet(tmp_path / "train.parquet")
    (record,) = load_snorkel(tmp_path / "train.parquet")
    assert record.question == "How big is X?" and record.correct is True and record.complete is False
    assert record.model == "claude-opus-4-20250514" and record.filing_url.endswith("/t.htm")


def test_decontamination_flags_paraphrases_not_unrelated_questions() -> None:
    evals = {
        "e1": "What was Lamb Weston's effective tax rate for the fiscal year that concluded on 5/31/2023, and how did it change?",
        "e2": "How many employees did Apple report at the end of fiscal 2024?",
    }
    train = [
        "What was Lamb Weston's effective tax rate for the fiscal year that ended on 5/31/2023, and how did it change?",
        "Compute Netflix's operating margin for 2022 from its 10-K.",
    ]
    report = decontaminate(train, evals)
    assert report.flagged == ["e1"]
    assert report.max_overlap["e1"] > 0.5 > report.max_overlap["e2"]
