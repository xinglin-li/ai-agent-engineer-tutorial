"""Running research tasks in parallel and grading them per source."""

import threading
from datetime import date
from typing import Any

from langchain_core.messages import AIMessage

from tradeassist.models import ScriptedChatModel
from tradeassist.rag.dense import FakeEmbedder
from tradeassist.research.datasets import ResearchTask, SnorkelRecord
from tradeassist.research.edgar import FilingRef
from tradeassist.research.evaluate import RunRecord, SerialEmbedder, evidence_for, grade, run_tasks, snorkel_tasks
from tradeassist.research.filing_parse import ParsedFiling, Section
from tradeassist.research.graph import build_research_graph
from tradeassist.research.store import CorpusStore
from tradeassist.research.tools import ResearchContext

URL = "https://www.sec.gov/Archives/edgar/data/732717/000073271725000013/t-20241231.htm"


def _store() -> CorpusStore:
    store = CorpusStore()
    body = "Item 7. MD&A\n" + "Postretirement interest cost was 4.6% of total interest expense in 2024. " * 40
    ref = FilingRef(
        "0000732717", "T", "10-K", "0000732717-25-000013", date(2025, 2, 13), date(2024, 12, 31), "t-20241231.htm", URL
    )
    store.add_filing(ref, ParsedFiling(body, [Section("7", "Item 7. MD&A", 0, len(body))], []))
    return store


class _Submitter(ScriptedChatModel):
    """Submits the question back as the answer, from any thread."""

    def invoke(self, messages: Any, *args: Any, **kwargs: Any) -> AIMessage:  # type: ignore[override]
        question = next(m.content for m in messages if m.type == "human")
        return AIMessage(
            "",
            tool_calls=[
                {
                    "name": "submit_final_result",
                    "args": {"final_result": f"answer to {question}"},
                    "id": f"c-{question}",
                }
            ],
        )


def test_run_tasks_in_parallel_keeps_task_order() -> None:
    store = _store()
    tasks = [ResearchTask(f"t{i}", "xbrl", f"q{i}", date(2025, 4, 7), f"**{i}.5%**", "xbrl-yoy") for i in range(6)]
    threads: set[str] = set()

    def context_for(task: ResearchTask) -> ResearchContext:
        threads.add(threading.current_thread().name)
        return ResearchContext(tenant="public", as_of=task.as_of, store=store, embedder=FakeEmbedder(16))

    records = run_tasks(tasks, build_research_graph(_Submitter(responses=[])), context_for, model_name="m", workers=3)
    assert [r.task_id for r in records] == [t.task_id for t in tasks]
    assert all(r.submitted and r.answer == f"answer to q{i}" and r.model == "m" for i, r in enumerate(records))
    assert len(threads) > 1


def test_snorkel_tasks_name_the_company_and_filing() -> None:
    link = "https://www.sec.gov/ix?doc=/Archives/edgar/data/0000732717/000073271725000013/t-20241231.htm"
    rec = SnorkelRecord(
        "0", "How significant is the interest burden?", "at_t", link, "model-a", "4.6%", True, True, "ok"
    )
    missing = SnorkelRecord("1", "Other?", "x", link.replace("732717", "999999"), "model-a", "x", False, True, "no")
    tasks, records = snorkel_tasks([rec, rec, missing], _store())
    assert len(tasks) == 1 and len(records) == 2
    (task,) = tasks
    assert task.question.startswith("For T, based on its 10-K filed 2025-02-13") and task.as_of == date(2025, 2, 13)
    assert task.tickers == ("T",) and records[0].task_id == task.task_id


def test_evidence_and_grading_per_source() -> None:
    store = _store()
    evidence = evidence_for(
        store, SerialEmbedder(FakeEmbedder(16)), "0000732717-25-000013", "postretirement interest burden 4.6%", k=2
    )
    assert len(evidence) == 2 and "4.6%" in evidence[0]

    def record(task_id: str, answer: str) -> RunRecord:
        return RunRecord(task_id, "src", "q", "m", answer, bool(answer), None, 1, 2, ["submit_final_result"], 0, 0.1)

    numeric = ResearchTask(
        "n", "nemotron-rl", "Rate?", date(2025, 4, 7), "**18.2%** and **-810bps**", "Numerical Reasoning"
    )
    assert grade(numeric, record("n", "18.2%, down 810 bps"))["correct"] is True
    assert grade(numeric, record("n", "18.2% only"))["score"] == 0.5

    rubric = [
        {"criterion": "States 4.6%", "severity": 1.0, "must_pass": True},
        {"criterion": "Explains", "severity": 1.0, "must_pass": False},
    ]
    vals = ResearchTask("v", "vals", "Q?", date(2025, 12, 31), "", "Market Analysis", rubric)
    from tradeassist.research.grade import ChatCorrectnessJudge, ChatRubricJudge

    rubric_judge = ChatRubricJudge(ScriptedChatModel(responses=[AIMessage("PASS"), AIMessage("FAIL")]))
    graded = grade(vals, record("v", "4.6%"), rubric_judge=rubric_judge)
    assert graded["correct"] is True and graded["score"] == 0.5

    snorkel = ResearchTask("s", "snorkel", "Burden?", date(2025, 2, 13), "", "snorkel")
    judge = ChatCorrectnessJudge(ScriptedChatModel(responses=[AIMessage("CORRECT")]))
    assert grade(snorkel, record("s", "4.6%"), correctness_judge=judge, evidence={"s": ["[1] 4.6%"]})["correct"] is True
    assert grade(snorkel, record("s", ""), correctness_judge=judge, evidence={"s": []}) == {
        "task_id": "s",
        "model": "m",
        "score": 0.0,
        "correct": False,
    }
