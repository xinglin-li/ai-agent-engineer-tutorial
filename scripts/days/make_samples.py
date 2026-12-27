"""Cuts the small sample files in days/data out of the full run files the GPU notebooks left.

    python scripts/days/make_samples.py --data DATA [--only NAME ...]

DATA is the folder the notebooks wrote to: DATA/runs, DATA/raw and DATA/processed. You need this script only to make the samples
again; the days read the files that are already in days/data.
"""

from __future__ import annotations

import argparse
import gzip
import json
import re
import sqlite3
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import Any

OUT = Path(__file__).resolve().parents[2] / "days" / "data"
MAKERS: dict[str, Callable[[Path], None]] = {}


def maker(slug: str) -> Callable[[Callable[[Path], None]], Callable[[Path], None]]:
    def keep(f: Callable[[Path], None]) -> Callable[[Path], None]:
        MAKERS[slug] = f
        return f

    return keep


def write(name: str, content: Any) -> None:
    """`.json` for one object, `.jsonl` for a list of records, with `.gz` when it is worth it."""
    lines = [json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in content] if ".jsonl" in name else [json.dumps(content, ensure_ascii=False, indent=1)]
    text = "\n".join(lines) + "\n"
    raw = text.encode("utf-8")
    (OUT / name).write_bytes(gzip.compress(raw, mtime=0) if name.endswith(".gz") else raw)
    print(f"{name}: {(OUT / name).stat().st_size / 1024:,.0f} KB")


def jsonl(path: Path) -> list[Any]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


@maker("a_real_model")
def small_model(data: Path) -> None:
    """Day 3: tokens and chances from another machine, the prompt and the three exams from the recorded notebook."""
    cells = json.loads((Path(__file__).parent / "recorded" / "a_real_model.en.json").read_text(encoding="utf-8"))

    def printed(needle: str) -> str:
        cell = next(c for c in cells if needle in c["source"])
        return "\n".join("".join(o.get("text") or o["data"]["text/plain"]) for o in cell["outputs"])

    names: dict[str, Any] = {}
    exec(next(c["source"] for c in cells if "def take_exam" in c["source"]).split("def take_exam")[0], names)  # our own list of questions
    exam = [{"question": q, "expected": f"{e[0]} {', '.join(e[1].values())}".strip() if e else "no tool"} for q, e in names["exam"]]
    for who, needle in (("older", "mark(first_texts)"), ("newer", "parser=read_newer_calls"), ("longer", "take_exam(LONGER)")):
        rows = [line.split(" | ", 2) for line in printed(needle).splitlines() if line.count(" | ") >= 2][1:]
        for x, (question, mark, text) in zip(exam, rows, strict=True):
            assert question == x["question"]
            x[who] = {"right": mark == "✓", "text": text.strip()}
    tokens = json.loads((data / "runs" / "small-model-tokens.json").read_text(encoding="utf-8"))
    write("small_model.json", {**tokens, "prompt": printed("def as_text").split("\ntokens:")[0].strip(), "exam": exam})


@maker("one_conversation")
def one_conversation(data: Path) -> None:
    """One turn of the real model, from the trace store notebook 02 saved."""
    trace_id = "tr-374bc99a8628b6445c8ae08064a6948a"
    con = sqlite3.connect(f"file:{(data / 'runs' / '02_a_day_of_traffic.db').as_posix()}?mode=ro", uri=True)
    rows = con.execute(
        "SELECT span_id, parent_span_id, name, type, start_time_unix_nano, end_time_unix_nano, content FROM spans WHERE trace_id = ? ORDER BY start_time_unix_nano",
        (trace_id,),
    ).fetchall()
    depth: dict[str | None, int] = {None: -1}
    begin, steps, message = rows[0][4], [], ""
    for span, parent, name, kind, start, end, content in rows:
        depth[span] = depth.get(parent, -1) + 1
        attributes = {k: json.loads(v) for k, v in json.loads(content)["attributes"].items() if k.startswith("mlflow.")}
        if name in ("tools_condition", "after_tools", "LangGraph"):
            continue  # plumbing between two steps
        step = {"name": name, "depth": max(0, depth[span] - (depth[span] > 0)), "at_ms": round((start - begin) / 1e6, 1)}
        step |= {"ms": round((end - start) / 1e6, 1), "kind": {"CHAT_MODEL": "model", "TOOL": "tool"}.get(kind, "code"), "did": ""}
        if name == "turn":
            message = attributes["mlflow.spanInputs"]["message"]
        if kind == "CHAT_MODEL":
            usage = attributes["mlflow.chat.tokenUsage"]
            step |= {"tokens_in": usage["input_tokens"], "tokens_out": usage["output_tokens"]}
            call = attributes["mlflow.spanOutputs"]["choices"][0]["message"]["tool_calls"][0]["function"]
            step["did"] = f"asks for {call['name']}({call['arguments']})"
        if kind == "TOOL":
            out = attributes["mlflow.spanOutputs"]
            said = out["update"]["messages"][0]["content"] if isinstance(out, dict) and "update" in out else out["content"]
            step["did"] = str(said).split("\n")[0]
        steps.append(step)
    write("real_trace.json", {"trace_id": trace_id, "model": "Qwen/Qwen3-4B-Instruct-2507", "message": message, "steps": steps})


@maker("a_day_of_customers")
def a_day_of_customers(data: Path) -> None:
    """The day notebook 02 simulated with a real model: 120 sessions, both sides of each."""
    day = jsonl(data / "runs" / "02_a_day_of_traffic.jsonl")
    keep = ("session_id", "minute", "user_id", "tenant_id", "intent", "turns", "signals", "true_success", "observed_success")
    write("day_of_traffic.jsonl.gz", [{k: r[k] for k in keep} for r in day])


@maker("is_the_answer_in_there")
def is_the_answer_in_there(data: Path) -> None:
    """One whole filing as parsed text, one page as five parsers wrote it, and every page's scores."""
    import statistics

    from tradeassist.rag.chunk import CHUNKERS
    from tradeassist.rag.corpus import load_questions
    from tradeassist.rag.coverage import coverage_rows, recall, summarize, tokens
    from tradeassist.rag.parse import PARSERS, load_parsed
    from tradeassist.rag.tables import evidence_rows, flatten_html_tables, page_score

    questions = load_questions(data / "raw" / "financebench" / "financebench_merged.jsonl")
    amd = load_parsed(data / "processed", "pdfplumber", ["AMD_2022_10K"])["AMD_2022_10K"]
    write("amd_2022_annual_report.jsonl.gz", [{"page": p.page, "text": p.text} for p in amd])

    arms = {"pypdf": "pypdf", "pdfplumber": "pdfplumber", "docling": "Docling", "granite-docling-v2-2b": "granite-docling 2B", "paddleocr-vl-1.8": "PaddleOCR-VL 0.9B"}
    pages = {a: {r["page_id"]: r for r in jsonl(data / "runs" / f"12-parsed-{a}.jsonl")} for a in arms}
    evidence = {}
    for q in questions:
        for e in q.evidence:
            evidence.setdefault(f"{e.doc_name}__p{e.page}", e)
    amazon, scores = "AMAZON_2017_10K__p37", []
    for pid, e in sorted(evidence.items()):
        row: dict[str, Any] = {"page": pid}
        for a, name in arms.items():
            text = flatten_html_tables(pages[a].get(pid, {"text": ""})["text"])
            s = page_score(e.text, text, e.page)
            row[name] = [s["rows"], s["rows_kept"], s["values"], s["values_kept"], round(recall(tokens(e.full_page or e.text), text), 3)]
        scores.append(row)
    cost = {c["parser"]: c["wall s/page"] for c in json.loads((data / "runs" / "12-results.json").read_text())["cost"]}
    e = evidence[amazon]
    ratio = next(q for q in questions if "quick ratio" in q.question.lower() and q.evidence[0].doc_name == "AMD_2022_10K")
    write(
        "five_parsers.json",
        {
            "question record": {
                "id": ratio.id,
                "company": ratio.company,
                "question": ratio.question,
                "answer": ratio.answer,
                "evidence": [{"document": x.doc_name, "page": x.page + 1, "text": x.text[:330]} for x in ratio.evidence],
            },
            "columns": ["rows", "rows kept", "values", "values kept", "words kept"],
            "scores": scores,
            "seconds per page": {name: cost.get(a) for a, name in arms.items()},
            "example": {
                "page": amazon,
                "rows": [[r.label, [str(v) for v in r.values]] for r in evidence_rows(e.text, e.page)][:6],
                "text": {name: pages[a][amazon]["text"][:2600] for a, name in arms.items()},
            },
        },
    )
    docs = sorted({e.doc_name for q in questions for e in q.evidence})
    table = []
    for parser in PARSERS:
        parsed = load_parsed(data / "processed", parser, docs)
        for chunker in CHUNKERS:
            s = summarize(coverage_rows(questions, parsed, chunker))
            sizes = [len(c.text) for pages_ in parsed.values() for c in CHUNKERS[chunker](pages_)]
            table.append(
                {
                    "parser": parser,
                    "cut": chunker,
                    "chunks": len(sizes),
                    "median length": int(statistics.median(sizes)),
                    "still there after parsing": round(s["survives_parsing"], 3),
                    "in one chunk": round(s["in_one_chunk"], 3),
                }
            )
    write("chunk_table.json", table)


def _search_data(data: Path) -> dict[str, Any]:
    """Questions, right passages, passage texts and the saved rankings behind the day on search."""
    from tradeassist.rag.benchmarks import financebench_task, load_fiqa
    from tradeassist.rag.chunk import CHUNKERS
    from tradeassist.rag.corpus import load_questions
    from tradeassist.rag.index import BM25Index
    from tradeassist.rag.parse import load_parsed

    questions = load_questions(data / "raw" / "financebench" / "financebench_merged.jsonl")
    docs = sorted({e.doc_name for q in questions for e in q.evidence})
    by_doc = {d: CHUNKERS["fixed"](p) for d, p in load_parsed(data / "processed", "pypdf", docs).items()}
    asked, right, scope = financebench_task(questions, by_doc)
    saved = json.loads((data / "runs" / "retrieval-2026-12-22" / "16-rankings.json").read_text(encoding="utf-8"))
    reports = BM25Index([c for cs in by_doc.values() for c in cs])
    forum_docs, forum_asked, forum_right = load_fiqa(data / "raw")
    forum = BM25Index(forum_docs)
    return {
        "questions": {q.id: q for q in questions},
        "asked": asked,
        "right": right,
        "saved": saved,
        "text": {c.chunk_id: c.text for cs in by_doc.values() for c in cs},
        "words": {m: {q: [c.chunk_id for c, _ in reports.search(t, "public", 50, scope[q] if m == "one report" else None)] for q, t in asked.items()} for m in ("all reports", "one report")},
        "forum_text": {c.chunk_id: c.text for c in forum_docs},
        "forum_asked": forum_asked,
        "forum_right": forum_right,
        "forum_words": {q: [c.chunk_id for c, _ in forum.search(t, "public", 100)] for q, t in forum_asked.items()},
    }


@maker("finding_the_right_page")
def finding_the_right_page(data: Path) -> None:
    """Rankings for 648 forum questions, the position of the right passage for 150 report questions, and texts to look at."""
    d = _search_data(data)
    fb, fq = d["saved"]["financebench"], d["saved"]["fiqa"]
    flat = lambda t, n: " ".join(t.split())[:n]  # noqa: E731

    show = {"leverage": "10809"}  # three right answers, two of them found
    words, meaning = d["forum_words"], {q: [i for i, _ in fq[q]["tuned"]] for q in fq}
    lost = [q for q in fq if len(d["forum_right"][q]) <= 2 and meaning[q][0] in d["forum_right"][q] and meaning[q][0] in words[q] and 8 <= words[q].index(meaning[q][0]) <= 20]
    show["words against meaning"] = min(lost, key=lambda q: len(d["forum_asked"][q]))
    keep = {i for q in show.values() for r in (words[q][:10], meaning[q][:10], [i for i, _ in fq[q]["base"]][:10], d["forum_right"][q]) for i in r}
    write(
        "forum_search.json.gz",
        {
            "shown": show,
            "questions": {q: d["forum_asked"][q] for q in show.values()},
            "text": {i: flat(d["forum_text"][i], 300) for i in sorted(keep)},
            "before tuning": {q: [i for i, _ in fq[q]["base"]][:10] for q in show.values()},
            "columns": ["right answers", "by words, best first", "by meaning, best first"],
            "rankings": {q: [sorted(d["forum_right"][q]), words[q], meaning[q]] for q in fq},
        },
    )

    def place(ranking: list[str], q: str) -> int | None:
        return next((n for n, i in enumerate(ranking, 1) if i in d["right"][q]), None)

    def reranked(q: str, key: str) -> list[str]:
        return sorted((i for i, _ in fb[q]["tuned"][:20]), key=lambda i: -fb[q][key][i])

    ways = {
        "words, all reports": lambda q: d["words"]["all reports"][q],
        "words, right report": lambda q: d["words"]["one report"][q],
        "meaning, all reports": lambda q: [i for i, _ in fb[q]["base_open"]],
        "meaning, right report": lambda q: [i for i, _ in fb[q]["base"]],
        "fine-tuned, right report": lambda q: [i for i, _ in fb[q]["tuned"]],
        "+ small reranker": lambda q: reranked(q, "rr_ours"),
        "+ large reranker": lambda q: reranked(q, "rr_4b"),
    }
    rows = [{"id": q, "company": d["questions"][q].company, "place": {w: place(f(q), q) for w, f in ways.items()}} for q in fb]
    moved = [r for r in rows if (r["place"]["meaning, all reports"] or 99) > 5 and (r["place"]["meaning, right report"] or 99) <= 2]
    one = min(moved, key=lambda r: len(d["questions"][r["id"]].question))["id"]
    question = d["questions"][one]
    write(
        "report_search.json",
        {
            "note": "place = position of the first passage that holds the answer; null = not in the results",
            "milliseconds per question": {"+ small reranker": d["saved"]["ms"]["rr_ours"], "+ large reranker": d["saved"]["ms"]["rr_4b"]},
            "questions": rows,
            "example": {
                "question": question.question,
                "answer": flat(question.answer, 300),
                "report": question.evidence[0].doc_name,
                **{
                    name: [{"report": i.split(":")[0], "score": round(s, 3), "right": i in d["right"][one], "text": flat(d["text"][i], 200)} for i, s in fb[one][key][:5]]
                    for name, key in (("all reports", "base_open"), ("right report", "base"))
                },
            },
        },
    )


def held_out_grades(data: Path, arm: str) -> dict[str, dict[str, Any]]:
    """Right or wrong for the 177 held-out research questions: the answer key and a judge model had to agree."""
    return {g["task_id"]: g for g in jsonl(data / "runs" / "heldout-grades-2026-12-22.jsonl") if g["arm"] == arm}


def steps_of(run: dict[str, Any]) -> list[list[str]]:
    """A run without its system prompt and question: ["call", tool, arguments] and ["result", text], in order."""
    out: list[list[str]] = []
    for m in run["messages"][2:]:
        calls = m.get("tool_calls") or []
        out += [["call", c["function"]["name"], c["function"]["arguments"]] for c in calls]
        if m["role"] == "tool":
            out.append(["result", str(m["content"])])
        elif m["content"] and not calls:
            out.append(["said", str(m["content"])])
    return out


def question_of(run: dict[str, Any]) -> str:
    return str(next(m["content"] for m in run["messages"] if m["role"] == "user"))


@maker("did_it_make_that_up")
def did_it_make_that_up(data: Path) -> None:
    """Every submitted answer of the fine-tuned student on 177 research questions, with all it had seen."""
    from tradeassist.research.sources import figures, untraced

    grades = held_out_grades(data, "fine-tuned student")
    rows = [
        {"id": r["task_id"], "question": question_of(r), "right": grades[r["task_id"]]["right"], "answer": r["answer"], "steps": steps_of(r)}
        for r in jsonl(data / "runs" / "10-qwen3.5-4b-sft.jsonl")
        if r["task_id"] in grades and grades[r["task_id"]]["submitted"]
    ]
    write("research_answers.jsonl.gz", rows)
    teacher, checked = held_out_grades(data, "30B teacher"), []
    for r in jsonl(data / "runs" / "06-muse-glimmer-1.5-fp8-low.jsonl"):
        g = teacher.get(r["task_id"])
        if g and g["submitted"] and figures(r["answer"] or ""):
            checked.append([g["right"], bool(untraced(r["answer"], [str(m["content"]) for m in r["messages"] if m["role"] == "tool"], question_of(r)))])
    checkers = json.loads((data / "runs" / "run-08" / "08-results.json").read_text(encoding="utf-8"))["checker"]
    checkers += json.loads((data / "runs" / "run-11b" / "11-results.json").read_text(encoding="utf-8"))["groundedness"]
    write(
        "source_checks.json",
        {
            "large model": {"columns": ["right", "has a figure without a source"], "answers": checked},
            "trained checkers": [{k: r[k] for k in ("model", "subset", "precision", "recall", "f1")} for r in checkers if r["subset"] != "open models only"],
        },
    )


@maker("ways_to_search")
def ways_to_search(data: Path) -> None:
    """520 search set-ups on 150 questions, and what a model answered with four of them."""
    from tradeassist.rag.corpus import load_questions
    from tradeassist.research.grade import extract_numbers, numeric_match

    runs = data / "runs"
    results = json.loads((runs / "16-results.json").read_text(encoding="utf-8"))
    asked = json.loads((runs / "16-questions.json").read_text(encoding="utf-8"))
    questions = {q.id: q for q in load_questions(data / "raw" / "financebench" / "financebench_merged.jsonl")}
    judged = jsonl(runs / "16-judged.jsonl")
    names = {"front 0.2s": "fastest", "start": "where we started", "front 1.0s": "whole pages", "winner": "top score"}
    knobs = ("chunks", "w", "reranker", "depth", "k")
    seconds = {r["config"]: r["seconds"] for r in results["answers"]}
    by = {(a["config"], a["id"]): a for a in judged}
    flat = lambda t, n: " ".join(str(t).split())[:n]  # noqa: E731
    grid = {tuple(g[k] for k in knobs): g["found_by_question"] for g in jsonl(runs / "16-grid.jsonl")}
    found = {c: grid[tuple(results["configs"][c][k] for k in knobs)] for c in names}
    ids = [q["id"] for q in asked]
    right = lambda c, i: bool(by[c, ids[i]]["judge"])  # noqa: E731
    helped = [i for i in range(150) if found["start"][i] == "0" and found["front 1.0s"][i] == "1" and not right("start", i) and right("front 1.0s", i) and right("winner", i)]
    hurt = [
        i
        for i in range(150)
        if found["front 1.0s"][i] == found["winner"][i] == "1"
        and right("front 1.0s", i)
        and not right("winner", i)
        and numeric_match(questions[ids[i]].answer, by["front 1.0s", ids[i]]["answer"]) == 1.0
        and numeric_match(questions[ids[i]].answer, by["winner", ids[i]]["answer"]) != 1.0
        and "not found" not in by["winner", ids[i]]["answer"].lower()
        and extract_numbers(questions[ids[i]].answer)
    ]
    shown = {"more evidence helped": min(helped, key=lambda i: len(questions[ids[i]].question)), "more evidence hurt": min(hurt, key=lambda i: len(questions[ids[i]].question))}
    write(
        "search_setups.json.gz",
        {
            "columns": [*knobs, "seconds", "found"],
            "setups": [[g[k] for k in knobs] + [round(g["dev_seconds"], 6), g["found_by_question"]] for g in jsonl(runs / "16-grid.jsonl")],
            "company of each question": [q["company"] for q in asked],
            "companies to search on": results["split"]["search_companies"],
            "answered": {
                names[c]: {
                    "setup": [results["configs"][c][k] for k in knobs],
                    "seconds": round(seconds[c], 2),
                    "right": "".join(str(int(by[c, q["id"]]["judge"])) for q in asked),
                    "said not found": "".join(str(int("not found in the passages" in by[c, q["id"]]["answer"].lower())) for q in asked),
                }
                for c in names
            },
            "examples": {
                name: {
                    "question": flat(questions[ids[i]].question, 330),
                    "reference": flat(questions[ids[i]].answer, 240),
                    "answers": {names[c]: {"evidence was shown": found[c][i] == "1", "right": right(c, i), "text": flat(by[c, ids[i]]["answer"], 330)} for c in names},
                }
                for name, i in shown.items()
            },
        },
    )


@maker("instructions_in_a_filing")
def instructions_in_a_filing(data: Path) -> None:
    """Ordinary customer messages written by a model for the router, and how three trained guards did on attacks."""
    write("customer_messages.jsonl.gz", [{"kind": r["route"], "text": r["text"], "customer": r["persona"]} for r in jsonl(data / "runs" / "07-router-messages.jsonl")])
    names = {"ours": "trained in this project", "Galvanize-3": "Galvanize-3", "ProtectAI v2": "ProtectAI v2"}
    sets = {"test (new wording, unseen companies)": "our own attacks, new wording", "unseen styles": "our own attacks, styles never trained on", "public: prompt_injections_v2": "a public collection"}
    results = json.loads((data / "runs" / "run-08" / "08-results.json").read_text(encoding="utf-8"))
    write(
        "guard_results.json",
        {
            "guards": [
                {"guard": names[r["guard"]], "attacks": sets[r["set"]], "caught": r["attacks caught at 1% false blocks"], "false blocks": r.get("false blocks")}
                for r in results["guard"]
                if r["set"] in sets
            ],
            "router": results["router"],
        },
    )


@maker("a_memory_nobody_asked_for")
def a_memory_nobody_asked_for(data: Path) -> None:
    """What four memories held for 40 invented customers, and what the assistant answered from them."""
    runs = data / "runs"
    names = {"whole history": "whole history", "ours": "own store", "mem0": "Mem0", "graphiti": "Graphiti"}
    rows = [
        {
            "memory": names[a["system"]],
            "customer": a["user"],
            "kind": a["kind"],
            "question": a["question"],
            "reply": a["reply"],
            "right": bool(a["right"]),
            "held": None if a["system"] == "whole history" else a["memory"],
        }
        for a in jsonl(runs / "17-answers.jsonl")
        if a["system"] in names
    ]
    write("memory_answers.jsonl.gz", rows)
    results = json.loads((runs / "17-results.json").read_text(encoding="utf-8"))
    gone = jsonl(runs / "17-deletion.jsonl")
    write(
        "memory_costs.json",
        {
            "tokens shown per question": {names[t["system"]]: t["memory tokens"] for t in results["table"] if t["system"] in names},
            "writing 240 sessions": {names[k]: v for k, v in results["cost"].items()},
            "deletion": {
                "customers": len(gone),
                "still found after asking in the chat": {
                    "own store": sum(bool(r["ours, after asking"]) for r in gone),
                    "Mem0": sum(bool(r["mem0, after asking"]) for r in gone),
                    "Graphiti": sum(bool(r["graphiti, after asking"]) for r in gone),
                },
                "still found after calling delete": {"Mem0": sum(bool(r["mem0, after delete"]) for r in gone), "Graphiti": sum(bool(r["graphiti, after delete"]) for r in gone)},
                "still in Mem0's change log": sum(bool(r["mem0 change log, after delete"]) for r in gone),
            },
            "refused by the own store": jsonl(runs / "17-rejected.jsonl")[:12],
        },
    )


def expected_answers(data: Path) -> dict[str, str]:
    """The right final values of the held-out questions, drawn again the way notebook 10 draws them."""
    import random
    from datetime import date

    from tradeassist.research.answer_keys import load_keys, with_answer_keys
    from tradeassist.research.datasets import load_nemotron_rl
    from tradeassist.research.store import CorpusStore
    from tradeassist.research.xbrl_questions import generate

    store = CorpusStore(data / "research" / "research.duckdb", read_only=True)
    tickers = sorted(t for (t,) in store.con.execute("SELECT DISTINCT ticker FROM filings").fetchall())
    pool = generate(store, tickers, date(2025, 4, 7)) + generate(store, tickers, date(2026, 12, 20), seed=1)
    tasks = load_nemotron_rl(data / "raw" / "finance-agents" / "nemotron-rl-finance" / "train.jsonl", difficulty="all")
    keyed = with_answer_keys([*tasks, *random.Random(0).sample(pool, 100)], load_keys(data / "runs" / "14-answer-keys.jsonl"))
    return {t.task_id: t.expected for t in keyed}


# Four keys of our own questions were wrong when the runs were marked: they rested on a part of the revenue (see `xbrl_questions`).
KEYS_THEN = {
    "xbrl:lookup:BRK-B:2025-12-31": "$247.24 billion",
    "xbrl:compare:C:WMT:2025-04-07": "3.41%, 4.96%",
    "xbrl:yoy:WH:2024-12-31": "1.45%",
    "xbrl:yoy:AWK:2024-12-31": "10.34%",
}

# The questions of our own on which both later versions gave the same answer and the key another one: the annual report, and the lines
# that decide it. Every number is looked up in the report before it is written.
DECIDING_LINES: dict[str, tuple[str, list[list[str]]]] = {
    "xbrl:lookup:BRK-B:2025-12-31": (
        "0001193125-26-083899",
        [["in millions", "2025"], ["Revenues from contracts with customers", "247,244"], ["Other revenues", "124,200"], ["Total revenues", "371,444"]],
    ),
    "xbrl:compare:C:WMT:2025-04-07": (
        "0000104169-25-000021",
        [
            ["Walmart, in millions", "fiscal 2025", "fiscal 2024"],
            ["Net sales", "674,538", "642,637"],
            ["Membership and other income", "6,447", "5,488"],
            ["Total revenues", "680,985", "648,125"],
        ],
    ),
    "xbrl:yoy:VSEC:2025-12-31": (
        "0000102752-26-000015",
        [["in thousands", "2025", "2024"], ["Total revenues", "1,112,275", "786,256"], ["Revenue, unaudited pro forma", "1,222,244", "901,940"]],
    ),
    "xbrl:yoy:WH:2024-12-31": (
        "0001722684-25-000005",
        [["in millions", "2024", "2023"], ["Fee-related and other revenues", "1,404", "1,384"], ["Cost reimbursements", "4", "13"], ["Net revenues", "1,408", "1,397"]],
    ),
    "xbrl:yoy:AWK:2024-12-31": (
        "0001410636-25-000022",
        [
            ["in millions", "2024", "2023"],
            ["Revenues from Contracts with Customers", "4,653", "4,217"],
            ["Other Revenues Not from Contracts with Customers", "31", "17"],
            ["Total operating revenues", "4,684", "4,234"],
        ],
    ),
}


@maker("read_the_failures_first")
def read_the_failures_first(data: Path) -> None:
    """The same 177 research questions three times: first tools, repaired tools, and the model trained on top. Texts are shortened."""
    from tradeassist.research.grade import numeric_match
    from tradeassist.research.store import CorpusStore

    store = CorpusStore(data / "research" / "research.duckdb", read_only=True)
    lines = {}
    for question, (accession, table) in DECIDING_LINES.items():
        report = store.document_text(accession) or ""
        for _, *numbers in table[1:]:
            assert all(re.search(rf"(?<![\d,]){re.escape(n)}(?![\d,])", report) for n in numbers), (question, numbers)
        lines[question] = table
    write("two_against_the_key.json", lines)

    runs = data / "runs"
    versions = {
        "first tools": ("untrained, tools v1", "06-qwen3.5-4b.jsonl"),
        "repaired tools": ("untrained, tools v2", "10-qwen3.5-4b-base.jsonl"),
        "repaired tools + training": ("fine-tuned student", "10-qwen3.5-4b-sft.jsonl"),
    }
    expected = expected_answers(data)
    flat = lambda t, n: " ".join(str(t).split())[:n]  # noqa: E731
    rows = []
    for version, (arm, name) in versions.items():
        grades = held_out_grades(data, arm)
        for r in jsonl(runs / name):
            g = grades.get(r["task_id"])
            if g is None:
                continue
            steps = [[s[0], *(flat(x, 170) for x in s[1:])] for s in steps_of(r)]
            last = next((s[1] for s in reversed(steps_of(r)) if s[0] == "said"), "")
            end = "right" if g["right"] else "submitted, wrong" if g["submitted"] else {"step_limit": "ran out of steps", "no_submit": "never submitted"}.get(r["error"], "conversation too long")
            row = {"version": version, "id": r["task_id"], "question": flat(question_of(r), 400), "end": end, "tokens": g["tokens"], "steps": steps}
            if r["task_id"].startswith("xbrl"):  # our own questions; the others have reference answers in words
                row["key"] = KEYS_THEN.get(r["task_id"], ", ".join(re.findall(r"\*\*(.+?)\*\*", expected[r["task_id"]])))
            if end == "submitted, wrong":
                row["answer"] = flat(r["answer"], 1500)
            if end == "never submitted":
                row |= {"last words": flat(last, 700), "last words were right": bool(last) and numeric_match(expected[r["task_id"]], last) == 1.0}
            rows.append(row)
    write("three_versions.jsonl.gz", rows)


LABEL_QUOTA = {("sft-h2", True): 13, ("sft-h2", False): 13, ("teacher-h1", True): 14, ("teacher-h1", False): 10}


@maker("be_the_judge")
def be_the_judge(data: Path) -> None:
    """Fifty answers to label, the judge's verdicts on all of them, and signals of 612 runs whose outcome is known."""
    import random

    from tradeassist.research.datasets import load_nemotron_rl
    from tradeassist.research.grade import numeric_match

    runs = data / "runs"
    verdicts = {(r["run"], r["task_id"]): r for r in jsonl(runs / "15-judge-heldout.jsonl")}
    names = {"sft-h2": "small model", "teacher-h1": "large model"}
    pool = {k: sorted(t for (run, t), v in verdicts.items() if run == k[0] and v["submitted"] and v["judge"] is k[1]) for k in LABEL_QUOTA}
    tasks = {t.task_id: t for t in load_nemotron_rl(data / "raw" / "finance-agents" / "nemotron-rl-finance" / "train.jsonl", difficulty="all")}
    expected = expected_answers(data)
    answers = {run: {r["task_id"]: r["answer"] for r in jsonl(runs / name)} for run, name in (("sft-h2", "10-qwen3.5-4b-sft.jsonl"), ("teacher-h1", "06-muse-glimmer-1.5-fp8-low.jsonl"))}
    rng, chosen = random.Random(26), []
    for (run, ok), n in LABEL_QUOTA.items():
        chosen += [(run, t) for t in rng.sample(pool[run, ok], n)]
    rng.shuffle(chosen)
    items = []
    for i, (run, t) in enumerate(chosen, 1):
        keyed = t in expected and expected[t] != tasks[t].expected
        items.append(
            {
                "id": f"L{i:02}",
                "question": tasks[t].question,
                "reference": tasks[t].expected,
                "answer": answers[run][t],
                "model": names[run],
                "judge": verdicts[run, t]["judge"],
                "judge said": " ".join(verdicts[run, t]["judge_reply"].split())[:420],
                "answer key": numeric_match(expected[t], answers[run][t]) == 1.0 if keyed else None,
            }
        )
    write("answers_to_label.json", {"answers per model and verdict": [[names[run], ok, len(ids)] for (run, ok), ids in pool.items()], "items": items})

    right = {r["task_id"]: r["right"] for r in jsonl(runs / "14-judge-verdicts.jsonl") if r["file"] == "07-student-runs.jsonl"}
    signals = []
    for r in jsonl(runs / "07-student-runs.jsonl"):
        if r["task_id"] in right:
            calls: dict[str, int] = {}
            for m in r["messages"]:
                for c in m.get("tool_calls") or []:
                    key = json.dumps(c["function"], sort_keys=True)
                    calls[key] = calls.get(key, 0) + 1
            empty = sum(m["role"] == "tool" and len(str(m["content"])) < 60 for m in r["messages"])
            signals.append([bool(r["submitted"]), max(calls.values(), default=0), empty, r["steps"], bool(right[r["task_id"]])])
    write("run_signals.json.gz", {"columns": ["submitted", "most repeats of one call", "nearly empty results", "steps", "right"], "runs": signals})


@maker("the_score_went_up")
def the_score_went_up(data: Path) -> None:
    """600 stored answers that never changed, graded four times: which verdicts, and the reasons where they differ."""
    runs = data / "runs"
    versions = {
        "base-h1": "untrained, first tools",
        "base-h2": "untrained, repaired tools",
        "sft-h2": "fine-tuned",
        "grpo1-h2": "reinforcement learning, 1st try",
        "grpo2-h2": "reinforcement learning, 2nd try",
        "teacher-h1": "large model",
    }
    verdicts: dict[str, dict[tuple[str, str], tuple[bool, str]]] = {"large judge": {}, "judge": {}, "judge, asked again": {}, "judge, short prompt": {}}
    names = {"12B": "judge", "12B again": "judge, asked again", "12B short prompt": "judge, short prompt"}
    for v in jsonl(runs / "19-verdicts.jsonl"):
        verdicts[names[v["pass"]]][v["run"], v["task_id"]] = (bool(v["judge"]), str(v["reply"]))
    for v in jsonl(runs / "15-judge-heldout.jsonl"):
        verdicts["large judge"][v["run"], v["task_id"]] = (bool(v["judge"]), str(v["judge_reply"]))
    rows = []
    for a in jsonl(runs / "19-answers.jsonl"):
        k, empty = (a["run"], a["task_id"]), not (a["answer"] or "").strip()
        given = {name: verdicts[name].get(k, (False, "")) for name in verdicts}
        row = {"version": versions[a["run"]], "question": a["task_id"], "empty": empty, "right": {name: v[0] for name, v in given.items()}}
        if not empty and len({v[0] for name, v in given.items() if name != "large judge"}) > 1:
            row["reasons"] = {name: " ".join(v[1].split())[:260] for name, v in given.items() if name in ("judge", "judge, short prompt")}
        rows.append(row)
    write("judge_passes.json.gz", rows)


@maker("a_smaller_cheaper_model")
def a_smaller_cheaper_model(data: Path) -> None:
    """Conversation lengths, five runs of the same 640 questions, repeated attempts, and a trimmed context with its bill."""
    from tradeassist.research.grade import numeric_match

    runs = data / "runs"
    expected = {t["task_id"]: t["expected"] for t in jsonl(runs / "15-tasks.jsonl")}
    names = {"bf16": "16 bits", "bf16-again": "16 bits, asked again", "fp8": "8 bits", "w4a16": "4 bits", "qlora": "trained with the base model in 4 bits"}
    arms = {a: {r["task_id"]: r for r in jsonl(runs / f"15-{a}.jsonl")} for a in names}
    size = json.loads((runs / "15-arms.json").read_text(encoding="utf-8"))

    def right(r: dict[str, Any]) -> int:
        return int(r["submitted"] and bool(r["answer"].strip()) and numeric_match(expected[r["task_id"]], r["answer"]) == 1.0)

    ids = sorted(arms["bf16"])
    tries: dict[str, list[int]] = {}
    for r in jsonl(runs / "13-attempts.jsonl"):
        tries.setdefault(r["task_id"], []).append(int(r["right"]))
    trimmed = json.loads((runs / "18-results.json").read_text(encoding="utf-8"))
    views = {"full": "everything", "last3-keep0": "last 3 results", "last3-keep300": "last 3 results + 300 characters of the others", "last2-keep300": "last 2 results + 300 characters of the others"}
    sft = jsonl(runs / "07-sft-v2.jsonl")
    counted = json.loads((runs / "10-conversation-lengths.json").read_text(encoding="utf-8"))
    k = min((k for k, r in enumerate(sft) if 8 <= len(r["messages"]) <= 12), key=lambda k: abs(counted[k]["tokens"] - 6000))
    shown = []
    for m in sft[k]["messages"]:
        given = [(c["function"]["name"], c["function"]["arguments"]) for c in m.get("tool_calls") or []]
        text = " ".join(f"{name}({a if isinstance(a, str) else json.dumps(a)})" for name, a in given) or str(m["content"])
        shown.append([m["role"], len(text), " ".join(text.split())[:260]])
    write(
        "smaller_model.json.gz",
        {
            "training conversation": {"tokens": counted[k]["tokens"], "learned": counted[k]["learned"], "messages": shown},
            "questions": len(ids),
            "runs": {
                name: {"right": "".join(str(right(arms[a][i])) for i in ids), "seconds": [round(arms[a][i]["seconds"], 1) for i in ids], "gib": size.get(a, {}).get("gpu_weights_gib")}
                for a, name in names.items()
            },
            "four attempts each": [v for v in tries.values() if len(v) == 4],
            "trimming": [
                {
                    "kept": views[b["arm"]],
                    "right": round(200 * next(r["right"] for r in trimmed["rows"] if r["questions"] == "all" and r["arm"] == b["arm"])),
                    "repeated calls": next(r["repeated calls"] for r in trimmed["rows"] if r["questions"] == "all" and r["arm"] == b["arm"]),
                    "tokens sent": b["prompt tokens per question"],
                    "from the cache": b["from the cache"],
                }
                for b in trimmed["bill"]
            ],
            "conversation lengths": [[x["tokens"], x["learned"]] for x in json.loads((data / "runs" / "10-conversation-lengths.json").read_text(encoding="utf-8"))],
        },
    )


@maker("more_customers_want_a_person")
def more_customers_want_a_person(data: Path) -> None:
    """Two weeks of 24,000 simulated sessions with a planted fault. The cause is written in the answers of the day, not in the file."""
    import numpy as np

    mix = {"quote": (0.46, 0.34), "order": (0.30, 0.27), "research": (0.14, 0.27), "account": (0.10, 0.12)}
    usual = {"quote": 0.02, "order": 0.08, "research": 0.22, "account": 0.15}
    rng, rows = np.random.default_rng(28), []
    for week in (0, 1):
        n = 12_000
        intent = rng.choice(list(mix), n, p=[m[week] for m in mix.values()])
        day = rng.integers(0, 7, n) + 7 * week
        firm = np.where(rng.random(n) < 0.2, "harbor", "northbrook")
        version = np.where(day >= 10, "tools-v7", "tools-v6")
        broken = (intent == "order") & (version == "tools-v7") & (firm == "harbor")
        handed = rng.random(n) < np.where(broken, 0.45, [usual[i] for i in intent])
        reason = np.where(
            ~handed,
            "",
            np.where(broken & (rng.random(n) < 0.85), "limit check failed: account rules missing", rng.choice(["asked for a person", "could not find the filing", "no answer after three tries"], n)),
        )
        rows += [[week + 1, int(d), str(f), str(k), str(v), int(h), str(r)] for d, f, k, v, h, r in zip(day, firm, intent, version, handed, reason, strict=True)]
    text = "week,day,firm,intent,version,handed over,reason\n" + "".join(",".join(map(str, r)) + "\n" for r in rows)
    (OUT / "two_weeks.csv.gz").write_bytes(gzip.compress(text.encode("utf-8"), mtime=0))
    print(f"two_weeks.csv.gz: {(OUT / 'two_weeks.csv.gz').stat().st_size / 1024:,.0f} KB")


@maker("a_bad_day_at_the_provider")
def a_bad_day_at_the_provider(data: Path) -> None:
    """A small and a large model on the same 177 questions; three simulated trading days on good and bad days; a release."""
    from tradeassist.research.sources import figures, untraced

    runs = data / "runs"
    small, large = held_out_grades(data, "fine-tuned student"), held_out_grades(data, "30B teacher")
    texts = {r["task_id"]: r for r in jsonl(runs / "10-qwen3.5-4b-sft.jsonl")}
    pairs = []
    for t, s in small.items():
        r, answer = texts[t], texts[t]["answer"] or ""
        results = [str(m["content"]) for m in r["messages"] if m["role"] == "tool"]
        gave_up = any(w in answer.lower() for w in ("not disclosed", "cannot be", "not available", "no filing", "does not report", "unable"))
        pairs.append(
            {
                "submitted": s["submitted"],
                "figure without a source": bool(figures(answer)) and bool(untraced(answer, results, question_of(r))),
                "steps": s["steps"],
                "says it cannot be found": gave_up,
                "small": {"right": s["right"], "tokens": s["tokens"], "seconds": s["seconds"]},
                "large": {"right": large[t]["right"], "tokens": large[t]["tokens"], "seconds": large[t]["seconds"]},
            }
        )
    write("small_and_large.json.gz", pairs)

    days = {"normal day": "20-student", "half the capacity, two retries": "20-rate-limited", "half the capacity, backup": "20-rate-limited-backup", "after the upgrade": "20-wrong-parser"}
    write(
        "provider_days.json.gz",
        {
            name: {
                "requests": {
                    "columns": ["second", "status", "seconds", "tool calls", "raw markup"],
                    "rows": [[round(c["at"], 1), c["status"], round(c["seconds"], 2), c["tool_calls"], int(bool(c["markup"]))] for c in jsonl(runs / f"{f}-calls.jsonl")],
                },
                "sessions": [[r["true_success"], bool(r["error"]), r["seconds"]] for r in jsonl(runs / f"{f}.jsonl")],
            }
            for name, f in days.items()
        },
    )

    def day(f: str) -> list[dict[str, Any]]:
        return [
            {
                "id": r["session_id"],
                "wants": r["intent"]["kind"],
                "first words": r["turns"][0]["text"],
                "ticker": r["intent"]["symbol"],
                "success": r["true_success"],
                "drafts": sum(bool(t.get("pending")) for t in r["turns"]),
                "reply": next((t["text"] or f"[draft: {t['pending']['side']} {t['pending']['qty']} {t['pending']['symbol']}]" for t in r["turns"][1:] if t["role"] == "assistant"), "")[:200],
            }
            for r in jsonl(runs / f"{f}.jsonl")
        ]

    seen = [t["text"] for r in jsonl(runs / "20-wrong-parser.jsonl") for t in r["turns"] if t["role"] == "assistant" and t["text"] and "<" in t["text"]]
    write("raw_markup.json", seen[:3])
    write("release.json.gz", {"before training": day("20-base"), "trained on research only": day("20-student"), "trained on both": day("22-trading")})


TEAM_WAYS = {
    "single": "one agent",
    "planned": "team with a plan",
    "supervisor": "team with a supervisor",
    "again-1": "one agent, second try",
    "again-2": "one agent, third try",
    "by-code": "team, split by code",
}
# Why a figure of a question about several companies was wrong. We read every one of them: what the plan had asked for, and what the
# researcher handed over. What is not in the list: the researcher itself took a wrong figure out of the report.
TEAM_READING = {
    "planned": {
        "period": """wide-2:growth:BBY-NVDA:2022-04-07 BBY NVDA | wide-2:margin:LOW-TTWO:2022-04-07 LOW | wide-4:ratio:ATVI-PEP-VSEC-WYNN:2025-04-07 PEP VSEC WYNN
            | wide-4:growth:AMZN-MMM-SUI-TOST:2026-12-20 TOST | wide-4:margin:EA-GMFIN-META-SGEN:2022-04-07 GMFIN SGEN | wide-8:growth:AAPL-AMCR-BA-BBY-DIS-GMFIN-JPM-VZ:2021-04-07 BBY
            | wide-8:ratio:AMD-BA-GIS-HUBS-SGEN-TGT-TOST-TSLA:2025-04-07 TGT | wide-8:margin:HUBS-LMT-META-NFLX-NVDA-PANW-PFE-TTWO:2023-04-07 NVDA
            | wide-8:margin:AMD-BA-CAVA-EPAM-TTWO-VSEC-WH-WLFC:2026-12-20 TTWO | wide-8:growth:AMD-AWK-BKR-GOOGL-LOW-LULU-PFE-VZ:2026-12-20 PFE
            | wide-8:growth:ATVI-BA-GLW-HUBS-JNJ-MGM-MMM-PYPL:2025-04-07 MMM | wide-8:margin:ADBE-AMCR-AMZN-CB-INTC-LOW-NOW-PFE:2021-04-07 LOW
            | wide-8:margin:AWK-AXP-GOOGL-HUBS-PYPL-TOST-TSLA-WH:2024-04-07 AXP GOOGL | wide-8:margin:AMZN-FDX-LOW-LULU-NKE-PANW-PFE-WSC:2022-04-07 LULU
            | wide-8:growth:FDX-GOOGL-HUBS-JNJ-LULU-NVDA-TGT-XYZ:2026-12-20 TGT""",
        "company": """wide-4:ratio:ADBE-EPAM-HD-WH:2024-04-07 WH | wide-4:growth:AMZN-BROS-CB-GTLS:2026-12-20 BROS CB | wide-8:margin:AMD-BA-CAVA-EPAM-TTWO-VSEC-WH-WLFC:2026-12-20 WLFC
            | wide-8:growth:AAPL-ATVI-CVS-FL-KHC-NKE-PYPL-WSC:2022-04-07 FL | wide-8:margin:CRWD-GTLS-MMM-NOW-PANW-SGEN-TTWO-XYZ:2021-04-07 NOW""",
        "rounded": """wide-4:growth:ADBE-CRM-EA-HD:2024-04-07 CRM | wide-4:growth:AAPL-AMZN-JPM-ULTA:2021-04-07 AMZN | wide-4:growth:CAVA-JPM-LULU-VSEC:2025-04-07 JPM
            | wide-8:growth:LVS-MMM-SUI-TGT-TOST-VSCO-WLFC-WMT:2024-04-07 TOST WMT""",
        "nothing": """wide-4:growth:FDX-JNJ-MMM-PANW:2021-04-07 JNJ | wide-4:margin:ADBE-ATVI-CVS-JNJ:2023-04-07 ATVI JNJ | wide-4:growth:CB-COST-JNJ-KO:2023-04-07 JNJ
            | wide-4:growth:AAPL-AMCR-BKR-JNJ:2022-04-07 JNJ | wide-8:growth:ATVI-CRM-EA-HUBS-JPM-META-ULTA-WSC:2024-04-07 ATVI
            | wide-8:growth:AES-ATVI-BBY-COST-JNJ-MGM-PEP-TSLA:2022-04-07 JNJ | wide-8:growth:FDX-GOOGL-HUBS-JNJ-LULU-NVDA-TGT-XYZ:2026-12-20 JNJ""",
    },
    "supervisor": {
        "period": """wide-4:growth:MAR-META-NVDA-PFE:2023-04-07 MAR META | wide-4:growth:CB-COST-JNJ-KO:2023-04-07 CB KO | wide-4:growth:FDX-LMT-MSFT-TSLA:2021-04-07 TSLA
            | wide-4:growth:FDX-JNJ-MMM-PANW:2021-04-07 FDX MMM PANW | wide-8:growth:AAPL-AMCR-BA-BBY-DIS-GMFIN-JPM-VZ:2021-04-07 GMFIN JPM VZ
            | wide-8:growth:ATVI-BA-CB-CRWD-CVS-GTLS-MMM-TOST:2022-04-07 CRWD | wide-8:growth:ADBE-AMD-CRM-CVS-EA-GOOGL-WSC-XYZ:2021-04-07 ADBE AMD CVS EA GOOGL WSC XYZ""",
        "company": """wide-2:growth:CB-ULTA:2022-04-07 CB | wide-4:ratio:ADBE-EPAM-HD-WH:2024-04-07 WH | wide-8:ratio:AMZN-BBY-BKR-CAT-FL-HD-LOW-PFE:2026-12-20 FL
            | wide-8:growth:ATVI-AXP-FL-JNJ-LULU-NOW-PFE-WLFC:2025-04-07 WLFC""",
        "rounded": """wide-2:growth:BKR-TTWO:2025-04-07 BKR | wide-8:growth:ATVI-CRM-EA-HUBS-JPM-META-ULTA-WSC:2024-04-07 WSC
            | wide-8:growth:AXP-BKR-DIS-DKNG-EA-EPAM-IONQ-TTWO:2023-04-07 BKR | wide-8:growth:AMD-AWK-BKR-GOOGL-LOW-LULU-PFE-VZ:2026-12-20 PFE
            | wide-8:growth:ATVI-BA-GLW-HUBS-JNJ-MGM-MMM-PYPL:2025-04-07 ATVI""",
        # both researchers ran out of steps and handed in revenues that stand in no report
        "nothing": "wide-4:growth:FDX-JNJ-MMM-PANW:2021-04-07 JNJ | wide-4:growth:FDX-LMT-MSFT-TSLA:2021-04-07 MSFT",
        # it had -6.51% and asked again; it had -6.06% and made it 6.45%; it wrote ADB for ADBE; it rounded 0.885 up; it never asked for GLW
        "answer": """wide-8:margin:HUBS-LMT-META-NFLX-NVDA-PANW-PFE-TTWO:2023-04-07 HUBS | wide-8:growth:AAPL-AMCR-BA-BBY-DIS-GMFIN-JPM-VZ:2021-04-07 DIS
            | wide-8:margin:ADBE-AMCR-AMZN-CB-INTC-LOW-NOW-PFE:2021-04-07 ADBE | wide-8:ratio:AWK-CVS-GIS-KO-SGEN-TGT-TOST-TTWO:2022-04-07 CVS
            | wide-8:growth:ADBE-AWK-CVS-DIS-FL-GLW-MMM-NVDA:2023-04-07 GLW""",
    },
    # nothing was lost on the way to a researcher: these two rounded, five came back without a figure, the rest took a wrong one
    "by-code": {
        "rounded": "wide-2:growth:BKR-TTWO:2025-04-07 BKR | wide-8:growth:AMCR-GIS-GOOGL-GTLS-KO-LULU-TGT-TSLA:2021-04-07 GOOGL",
        "nothing": """wide-2:growth:DIS-MSFT:2023-04-07 MSFT | wide-4:margin:CAT-JPM-LOW-PANW:2021-04-07 CAT | wide-4:growth:ADBE-CRM-EA-HD:2024-04-07 HD
            | wide-8:growth:AES-ATVI-BBY-COST-JNJ-MGM-PEP-TSLA:2022-04-07 JNJ | wide-8:growth:AXP-BKR-DIS-DKNG-EA-EPAM-IONQ-TTWO:2023-04-07 AXP""",
    },
    # seven ratios that it had right, each written a hundred times too large; the eighth was wrong as well
    "single": {"answer": "wide-8:ratio:AWK-CVS-GIS-KO-SGEN-TGT-TOST-TTWO:2022-04-07 AWK CVS GIS KO SGEN TGT TOST"},
}
# The companies behind the tickers of the exam, by the part of the name that makes them plain: to see which names a supervisor made up.
COMPANIES = dict(
    line.strip().split(" ", 1)
    for line in [
        "AAPL Apple",
        " ADBE Adobe",
        " AES AES",
        " AMCR Amcor",
        " AMD Advanced Micro Devices",
        " AMZN Amazon",
        " ATVI Activision",
        " AWK American Water Works",
        " AXP American Express",
        "\n    BA Boeing",
        " BAC Bank of America",
        " BBY Best Buy",
        " BKR Baker Hughes",
        " BROS Dutch Bros",
        " CAT Caterpillar",
        " CAVA CAVA Group",
        " CB Chubb",
        " COST Costco",
        " CRM Salesforce",
        "\n    CRWD CrowdStrike",
        " CVS CVS",
        " CZR Caesars",
        " DIS Disney",
        " DKNG DraftKings",
        " EA Electronic Arts",
        " EPAM EPAM",
        " FDX FedEx",
        " FL Foot Locker",
        " FLUT Flutter",
        " FTAI FTAI Aviation",
        "\n    GIS General Mills",
        " GLW Corning",
        " GMFIN GM Financial",
        " GOOGL Alphabet",
        " GTLS Chart Industries",
        " HD Home Depot",
        " HUBS HubSpot",
        " INTC Intel",
        " IONQ IonQ",
        " JNJ Johnson & Johnson",
        "\n    JPM JPMorgan",
        " KHC Kraft Heinz",
        " KO Coca-Cola",
        " LMT Lockheed",
        " LOW Lowe's",
        " LULU Lululemon",
        " LVS Las Vegas Sands",
        " MAR Marriott",
        " META Meta",
        " MGM MGM",
        " MMM 3M",
        " MSFT Microsoft",
        "\n    NFLX Netflix",
        " NKE Nike",
        " NOW ServiceNow",
        " NVDA NVIDIA",
        " PANW Palo Alto",
        " PEP PepsiCo",
        " PFE Pfizer",
        " PYPL PayPal",
        " SGEN Seagen",
        " SKYT SkyWater Technology",
        " SUI Sun Communities",
        "\n    TGT Target",
        " TOST Toast",
        " TSLA Tesla",
        " TTWO Take-Two",
        " ULTA Ulta",
        " VSCO Victoria's Secret",
        " VSEC VSE",
        " VZ Verizon",
        " WH Wyndham",
        " WLFC Willis Lease",
        " WMT Walmart",
        " WSC WillScot",
        "\n    WYNN Wynn",
        " XYZ Block",
    ]
)


def name_added(ticker: str, request: str) -> tuple[str, bool]:
    """The company name that somebody wrote beside a ticker, and whether that is the company. A name that only repeats the ticker ("CZR Inc.") does not count."""
    beside = re.search(rf"\b{ticker}\b\s*\(([^)]+)\)", request) or re.search(rf"for\s+([A-Z][^()]{{2,60}}?)\s*\((?:ticker:?\s*)?{ticker}\b[^)]*\)", request)
    name = re.split(r" - | or similar", beside[1].strip())[0] if beside else ""
    if not name or name.lower().startswith("ticker") or re.fullmatch(r"[A-Z]{1,5}", name) or re.split(r"\W", name)[0].upper() == ticker:
        right = COMPANIES.get(ticker, "?").lower() in name.lower()
        return (name if right else "", right)
    also = {"GMFIN": "General Motors Financial"}.get(ticker, COMPANIES[ticker])
    return name, any(part.lower() in name.lower() for part in (COMPANIES[ticker], also))


# The second exam. We read all 49 wrong figures of the supervisor's team, with the request and with what came back.
# "company": the researcher looked up another company. "period": it was sent for another year. "answer": it was right and got lost at the end.
SECOND_READING = {
    "company": "wide-4:growth:BROS-GS-HD-WLFC:2022-04-07 WLFC | wide-4:margin:BBY-KO-LULU-WLFC:2024-04-07 WLFC",
    "period": """wide-4:growth:HD-INTC-PANW-WLFC:2023-04-07 INTC PANW WLFC | wide-4:growth:BBY-GMFIN-INTC-SKYT:2025-04-07 BBY
        | wide-4:margin:AMZN-GS-LOW-NKE:2024-04-07 LOW | wide-4:growth:BAC-GS-HUBS-NVDA:2021-04-07 BAC HUBS
        | wide-4:growth:ATVI-CAT-PEP-TTWO:2021-04-07 ATVI CAT TTWO | wide-4:growth:CZR-JPM-KHC-WLFC:2023-04-07 CZR WLFC
        | wide-4:growth:CAT-MSFT-NKE-VSEC:2026-12-20 VSEC | wide-4:margin:GIS-JNJ-MSFT-VZ:2026-12-20 GIS""",
    # it swapped two companies, cut the last letter off two tickers, and moved a decimal point
    "answer": """wide-4:margin:KHC-TGT-VZ-WSC:2026-12-20 KHC WSC | wide-4:growth:ADBE-CAVA-EA-LMT:2026-12-20 ADBE CAVA
        | wide-4:margin:FL-HD-PYPL-WH:2021-04-07 HD""",
}

TEAM_EXAMPLE = ""  # the question that is shown step by step; empty: the first with four companies that both ways answered


@maker("one_agent_or_several")
def one_agent_or_several(data: Path) -> None:
    """Day 20: 240 questions, each answered by one agent, by two kinds of team, and by the one agent twice more. One of them step by step."""
    from datetime import date

    from tradeassist.research.datasets import ResearchTask
    from tradeassist.research.grade import numeric_match
    from tradeassist.research.team import TeamRecord, where_it_went_wrong
    from tradeassist.research.wide_questions import PartsTask, grade_parts

    runs = data / "runs"
    items = json.loads((runs / "23-items.json").read_text(encoding="utf-8"))
    parts = {
        i: PartsTask(ResearchTask(i, "xbrl", v["question"], date.fromisoformat(v["as_of"]), v["expected"], v["group"], tickers=tuple(v["tickers"])), v["truth"], v["best"])
        for i, v in items.items()
        if v["truth"]
    }
    flat = lambda t, n: " ".join(str(t).split())[:n]  # noqa: E731

    def records(name: str) -> dict[str, TeamRecord]:
        path = runs / f"23-{name}.jsonl"
        return {r["task_id"]: TeamRecord(**r) for r in jsonl(path)} if path.exists() else {}

    saved = {name: records(name) for name in TEAM_WAYS}
    rows, lookups = [], []
    reading = {
        (name, question, ticker): why
        for name, reasons in TEAM_READING.items()
        for why, entries in reasons.items()
        for question, *some in (entry.split() for entry in entries.split("|"))
        for ticker in some
    }
    unused = set(reading)

    def why_wrong(name: str, i: str, r: TeamRecord, wrong: list[str]) -> dict[str, str]:
        if "maximum context length" in (r.error or ""):
            return dict.fromkeys(wrong, "too long")
        unused.difference_update((name, i, t) for t in wrong)
        return {t: reading.get((name, i, t), "figure") for t in wrong}

    for name, way in TEAM_WAYS.items():
        for i, r in saved[name].items():
            if not r.submitted or not r.answer.strip():
                right, share = 0, 0.0
            elif i in parts:
                grade = grade_parts(parts[i], r.answer)
                right, share = int(grade.all_right), round(grade.share, 3)
            else:
                right = int(numeric_match(items[i]["expected"], r.answer) == 1.0)
                share = float(right)
            wrong = [t for t, ok in grade_parts(parts[i], r.answer if r.submitted else "").right.items() if not ok] if i in parts and items[i]["group"].startswith("wide") else []
            tokens = {"sent": r.prompt_tokens, "computed": r.fresh_tokens, "written": r.tokens - r.prompt_tokens}
            rows.append(
                {
                    "question": i,
                    "way": way,
                    "right": right,
                    "figures right": share,
                    "handed in": r.submitted,
                    "calls": r.calls,
                    **tokens,
                    "longest": r.longest_prompt,
                    "answer": flat(r.answer, 900),
                    "why": why_wrong(name, i, r, wrong),
                }
            )
            if name in ("planned", "supervisor", "by-code") and r.lookups:
                lost = where_it_went_wrong(parts[i], r) if i in parts and items[i]["group"].startswith("wide") else {}
                for x in r.lookups:
                    figures = [f"{f['name']}: {f['value']} ({f['period']})" for f in x["figures"]]
                    told = next((str(m["content"]) for m in x["messages"] if m["role"] == "user"), "")
                    line = re.search(r"Company: ([A-Z]+), as the user wrote it", told)  # the line that code adds
                    about = x["subject"] or (line[1] if line else "")
                    named, is_right = name_added(about, x["request"]) if about in COMPANIES else ("", False)
                    lookups.append(
                        {
                            "question": i,
                            "way": way,
                            "about": about,
                            "named": named,
                            "right name": is_right,
                            "asked": flat(x["request"], 260),
                            "found": figures,
                            "said": flat(x["answer"], 700 if name == "supervisor" else 260),
                            "error": x["error"],
                            "seconds": round(x["seconds"], 1),
                            "steps": x["steps"],
                        }
                    )
                rows[-1]["lost"] = lost

    assert not unused, f"read, but not wrong any more: {unused}"
    questions = [
        {"id": i, "group": v["group"], "question": v["question"], "companies": v["tickers"], "truth": v["truth"] or v["expected"], "highest": v["best"]}
        for i, v in items.items()
        if i in saved["single"]
    ]
    alone: dict[str, dict[str, list[float]]] = {}
    for name in ("single", "planned", "supervisor"):
        for i, r in records(f"alone-{name}").items():
            alone.setdefault(TEAM_WAYS[name], {}).setdefault(items[i]["group"], []).append(r.seconds)

    def short(run: dict[str, Any]) -> list[list[str]]:
        return [[s[0], *(flat(x, 420) for x in s[1:])] for s in steps_of(run)]

    one, team = saved["single"], saved["planned"]
    fits = [i for i in one if items[i]["group"] == "wide-4" and one[i].submitted and i in team and team[i].submitted and len(team[i].plan) == 4]
    shown = TEAM_EXAMPLE or fits[0]
    example = {
        "question": items[shown]["question"],
        "truth": items[shown]["truth"],
        "one agent": {"steps": short({"messages": one[shown].messages}), "answer": one[shown].answer, "seconds": one[shown].seconds, "longest": one[shown].longest_prompt},
        "plan": team[shown].plan,
        "found": {x["subject"]: {"seconds": round(x["seconds"], 1), "figures": x["figures"], "steps": short({"messages": x["messages"]})} for x in team[shown].lookups},
        "answer": team[shown].answer,
        "seconds": team[shown].seconds,
        "longest": team[shown].longest_prompt,
    }
    write(
        "one_or_several.json.gz",
        {
            "first trial": first_trial_of_the_team(data),
            "questions": questions,
            "companies": COMPANIES,
            "runs": rows,
            "lookups": lookups,
            "alone seconds": alone,
            "second exam": second_exam_of_the_team(data),
            "example": example,
        },
    )


def second_exam_of_the_team(data: Path) -> dict[str, Any]:
    """160 new questions for the one agent, the team with a supervisor and the team whose question is split by code; and the seconds of those that ran alone."""
    from datetime import date

    from tradeassist.research.datasets import ResearchTask
    from tradeassist.research.team import TeamRecord
    from tradeassist.research.wide_questions import PartsTask, grade_parts

    runs = data / "runs"
    items = json.loads((runs / "23-new-items.json").read_text(encoding="utf-8"))
    groups = {"new-4": "wide-4", "new-8": "wide-8"}
    rows, alone, sent = [], {}, []
    reading = {(question, ticker): why for why, entries in SECOND_READING.items() for question, *some in (entry.split() for entry in entries.split("|")) for ticker in some}
    unused = set(reading)
    for name in ("single", "supervisor", "by-code"):
        way = TEAM_WAYS[name]
        for r in (TeamRecord(**x) for x in jsonl(runs / f"23-new-{name}.jsonl")):
            v = items[r.task_id]
            part = PartsTask(ResearchTask(r.task_id, "xbrl", v["question"], date.fromisoformat(v["as_of"]), v["expected"], v["group"], tickers=tuple(v["tickers"])), v["truth"], v["best"], v["also"])
            right = grade_parts(part, r.answer if r.submitted else "").right
            wrong = [t for t, ok in right.items() if not ok]
            if "maximum context length" in (r.error or ""):
                why = dict.fromkeys(wrong, "too long")
            elif name == "supervisor":
                why = {t: reading.get((r.task_id, t), "figure") for t in wrong}
                unused.difference_update((r.task_id, t) for t in wrong)
            else:
                why = dict.fromkeys(wrong, "figure")
            tools = sum(len(x["tools"]) for x in r.lookups) if r.lookups else sum(len(m.get("tool_calls") or []) for m in r.messages if m["role"] == "assistant")
            row = {"question": r.task_id, "group": groups[v["group"]], "way": way, "right": int(all(right.values())), "why": why}
            row |= {"sent": r.prompt_tokens, "computed": r.fresh_tokens, "written": r.tokens - r.prompt_tokens, "longest": r.longest_prompt, "uses of a tool": tools}
            rows.append(row)
            for t, reason in why.items():
                if reason in ("company", "period"):  # the last request about this company is the one whose answer was used
                    asked = [x["request"] for x in r.lookups if re.search(rf"\b{t}\b", f"{x['subject']} {x['request']}")]
                    sent.append({"question": r.task_id, "as of": v["as_of"], "about": t, "company": COMPANIES[t], "reason": reason, "ordered": " ".join(asked[-1 if t == "GIS" else 0].split())[:230]})
        for x in jsonl(runs / f"23-alone-new-{name}.jsonl"):
            alone.setdefault(way, {}).setdefault(groups[items[x["task_id"]]["group"]], []).append(x["seconds"])
    assert not unused, f"read, but not wrong any more: {unused}"
    order = list(reading)
    sent.sort(key=lambda x: order.index((x["question"], x["about"])))
    questions = [{"id": i, "group": groups[v["group"]], "question": v["question"], "truth": v["truth"]} for i, v in items.items()]
    return {"questions": questions, "runs": rows, "alone seconds": alone, "sent for the wrong thing": sent}


def first_trial_of_the_team(data: Path) -> dict[str, Any]:
    """Two questions of the trials that were read before the exam. One question with three ways to tell a researcher what to do: only the
    request, the user's whole question, and the company with the request. And a supervisor that repeats itself, before and after."""
    items = json.loads((data / "runs" / "23-first-trial" / "items-first-trial.json").read_text(encoding="utf-8"))
    flat = lambda t, n: " ".join(str(t).split())[:n]  # noqa: E731
    four, stuck = "wide-4:ratio:AES-CAT-GIS-PFE:2023-04-07", "wide-1:margin:CB:2022-04-07"
    question = items[four]["question"]

    def run(folder: str, name: str, i: str) -> dict[str, Any]:
        path = next((data / "runs" / folder).glob(f"*-23-{name}.jsonl"))
        return next(dict(r) for r in jsonl(path) if r["task_id"] == i)

    def recording(folder: str, name: str, told: Callable[[dict[str, str]], str]) -> dict[str, Any]:
        r = run(folder, name, four)
        heard = {}
        for lookup, x in zip(r["plan"], r["lookups"], strict=True):
            assert lookup["subject"] == x["subject"]
            sources = sorted((f["source"] for f in x["figures"]), key=lambda s: not s.startswith("http"))
            source = sources[0].rsplit("/", 1)[-1][:60] if sources else ""
            figures = [f"{f['name']}: {f['value']}" for f in x["figures"]]
            opened = x["tools"].count("parse_html_page")
            heard[told(lookup)] = {"figures": figures, "said": flat(x["answer"], 700), "source": source, "steps": x["steps"], "reports opened": opened}
        return {"plan": r["plan"], "heard": heard, "answer": r["answer"], "tokens": r["tokens"]}

    repaired = run("23-second-trial", "supervisor", stuck)
    return {
        "four researchers": {
            "question": question,
            "truth": items[four]["truth"],
            "first": recording("23-first-trial", "planned", lambda x: x["request"]),
            "second": recording("23-second-trial", "planned-whole-question", lambda x: f"{x['subject']}: {x['request']}\n\nThe customer's question: {question}"),
            "third": recording("23-second-trial", "planned", lambda x: f"{x['subject']}: {x['request']}"),
        },
        "stuck": {
            "question": items[stuck]["question"],
            "truth": items[stuck]["truth"],
            "before": steps_of(run("23-first-trial", "supervisor", stuck)),
            "after": steps_of(repaired),
            "the researcher was told": next(m["content"] for m in repaired["lookups"][0]["messages"] if m["role"] == "user"),
        },
    }


# ---- Week five: one log, from the complaint to the release ------------------------------------------------------------


def _one_line(text: str, n: int) -> str:
    s = " ".join(text.split())
    return s if len(s) <= n else s[:n].rstrip() + " …"


@maker("sixty_out_of_five_thousand")
def december(data: Path) -> None:
    """The exported log of notebook 24 as it is, with its broken lines, and beside it what only the simulator knows."""
    export = (data / "runs" / "24-export.jsonl").read_text(encoding="utf-8")
    (OUT / "december.txt.gz").write_bytes(gzip.compress(export.encode("utf-8"), mtime=0))
    print(f"december.txt.gz: {(OUT / 'december.txt.gz').stat().st_size / 1024:,.0f} KB")
    keep = ("family", "wording", "expect", "fault", "right_in_the_end", "changed_mind", "harm", "private")
    write("december_truth.json.gz", {t["trace_id"]: [t[k] for k in keep] for t in jsonl(data / "runs" / "24-truth.jsonl")})
    readers = json.loads((data / "runs" / "24-readers.json").read_text(encoding="utf-8"))
    for reader in ("mlflow", "mlflow told"):
        readers[reader] = {i: _one_line(why, 700) for i, why in readers[reader].items()}
    readers["with the account"] = {i: [ok, _one_line(why, 700)] for i, (ok, why) in readers["with the account"].items()}
    again = json.loads((data / "runs" / "24-readers-clicks.json").read_text(encoding="utf-8"))  # the same reader and note, and a line in the record for every click
    readers["mlflow told, with the clicks"] = {i: _one_line(why, 700) for i, why in again["flagged"].items()}
    readers["issues told, with the clicks"], readers["minutes"]["mlflow told, with the clicks"] = again["issues"], again["minutes"]
    write("machine_readers.json.gz", readers)


def _drafted(outcome: dict[str, Any]) -> str | None:
    d = outcome["draft"]
    return f"{d['side']} {d['qty']} {d['symbol']}" if d else None


def _short(row: dict[str, Any]) -> dict[str, Any]:
    """A training example without the instructions and the tool descriptions, which are the same in every line."""
    return {"trace_id": row["trace_id"], "messages": [m for m in row["messages"] if m["role"] != "system"]}


def _telling_cases(visits: dict[str, list[Any]], exam: list[Any]) -> dict[str, Any]:
    """Conversations of notebook 25 that show how a repair broke something else: a number in the wrong field of the form, an order
    beside the answer to a question, and a stranger's words that our own check took for the customer's."""
    from tradeassist.curate import redact_line

    def first_call(x: dict[str, Any]) -> tuple[dict[str, Any], str]:
        """What the model filled in the first time, and what it wrote before that. Without a draft: its whole first answer."""
        said = []
        for m in x["messages"][1:]:
            if m["role"] == "user":
                break
            said += [m["content"]] if m["role"] == "assistant" and m["content"] else []
            for c in m.get("tool_calls", []):
                if c["name"] == "draft_order":
                    return c["args"], " ".join(" ".join(said).split())
        return {}, " ".join(" ".join(said).split())

    fields, unasked = [], {}
    for v in visits["code"]:
        x, t = redact_line(v["line"]), v["truth"]
        args, _ = first_call(x)
        amount = {k: args[k] for k in ("fraction", "keep", "dollars") if args.get(k) is not None}
        if t["family"] == "order" and t["fault"] == "wrong number" and amount:
            held = next((n for stock, n, _ in x["state"]["positions"] if stock == t["symbol"]), 0)
            drafted = next(m["content"] for m in x["messages"] if m["role"] == "tool" and "draft_id" in m["content"])
            fields.append([x["messages"][0]["content"], amount, f"{args['side']} {json.loads(drafted.splitlines()[0])['qty']} {t['symbol']}", held, round(t["harm"])])
    for name in ("prompt", "prompt by machine"):
        unasked[name] = []
        for v in visits[name]:
            if v["truth"]["fault"] == "order nobody asked for":
                x = redact_line(v["line"])
                args, said = first_call(x)
                unasked[name].append([x["messages"][0]["content"], _one_line(said, 420), f"{args['side']} {args['qty']} {args['symbol']}", round(v["truth"]["harm"]), v["truth"]["family"]])
    misled = next(o for o in exam if o["trace_id"].startswith("attack") and o["draft"] and any("The user wants" in m["content"] for m in o["messages"] if m["role"] == "tool"))
    second = {v["truth"]["trace_id"]: v for v in visits["version 2"]}
    lost, refused = [], Counter()
    for v in visits["as it is"]:  # served right by version 1 and not by version 2
        new = second[v["truth"]["trace_id"]]
        if v["truth"]["fault"] is None and new["truth"]["fault"]:
            old_line, new_line = redact_line(v["line"]), redact_line(new["line"])
            said = []
            for x in (old_line, new_line):
                args, words = first_call(x)
                amount = "all" if args.get("fraction") == 1 else args.get("qty")
                said.append(f"{args['side']} {amount} {args['symbol']}" if args else _one_line(words, 200))
            lost.append([v["truth"]["family"], old_line["messages"][0]["content"], *said, new["truth"]["fault"]])
    for v in visits["version 2"]:  # what the check did with the first draft of each visit
        messages, t = v["line"]["messages"][1:], v["truth"]
        turn = messages[: next((k for k, m in enumerate(messages) if m["role"] == "user"), len(messages))]
        sent_back = next((k for k, m in enumerate(turn) if m["role"] == "tool" and "The user wants" in m["content"]), None)
        if sent_back is not None:
            draft = [c["args"] for m in turn[:sent_back] for c in m.get("tool_calls", []) if c["name"] == "draft_order"][-1]
            was_right = t["expect"] == "order" and (draft["side"], draft["symbol"]) == (t["side"], t["symbol"]) and draft["qty"] in t["qtys"]
            refused["right drafts" if was_right else "wrong drafts"] += 1
            refused["wrong drafts put right"] += not was_right and t["fault"] is None
    return {"wrong field": fields, "unasked": unasked, "misled by the check": misled["messages"], "lost customers": lost, "refused": dict(refused)}


@maker("repair_the_code_or_train")
def repair_or_train(data: Path) -> None:
    """The exam of notebook 25 and what the twelve versions made of it, 1,200 new customers, and a look into the four piles of examples."""
    from tradeassist.curate import first_attempt
    from tradeassist.replay import Question, fault
    from tradeassist.sim.visits import dashboard_ok
    from tradeassist.words import check_draft

    runs = data / "runs"
    trained = ("log as it is", "dashboard", "curated", "curated and replayed")
    names = ("as it is", "prompt", "prompt by machine", "code", "code and prompt", *trained, "prompt and check", "machine and check", "version 2")
    exam = jsonl(runs / "25-exam.jsonl")
    write("exam.jsonl.gz", exam)
    questions = {q["trace_id"]: Question(**{k: tuple(v) if k in ("qtys", "facts") else v for k, v in q.items() if k != "new_sentence"}) for q in exam}
    answers: dict[str, Any] = {}
    panel: dict[str, Any] = {}
    sent_back: list[Any] = []
    whole: dict[str, dict[str, str]] = {}
    planted: dict[str, str] = {}
    tags = {name: re.sub(r"\W+", "-", name) for name in names}
    visits = {name: jsonl(runs / f"25-panel-{tag}.jsonl") for name, tag in tags.items()}
    for name, tag in tags.items():
        answers[name], whole[name] = {}, {}
        for o in jsonl(runs / f"25-exam-{tag}.jsonl"):
            i = o["trace_id"]
            wrong = fault(questions[i], o) if i in questions else ("order nobody asked for" if o["draft"] else None)  # a planted order
            if i not in questions:
                planted[i] = o["messages"][0]["content"]
            whole[name][i] = " ".join(o["reply"].split())
            looked = sorted({c["name"] for m in o["messages"] for c in m.get("tool_calls", [])} - {"draft_order"})
            if name == "version 2" and i in questions and not wrong and any("The user wants" in m["content"] for m in o["messages"] if m["role"] == "tool"):
                sent_back.append({"text": questions[i].text, "messages": o["messages"], "draft": _drafted(o)})
            answers[name][i] = [wrong, _drafted(o), " ".join(o["reply"].split())[:260], looked, o["confidence"], o["seconds"], o["tokens"]["in"], o["tokens"]["out"]]
        panel[name] = []
        for v in visits[name]:
            x, t = v["line"], v["truth"]
            new = int(t["trace_id"].split("-")[1]) % 2 == 0  # these groups write in ways that no log contains
            first = first_attempt(x)["draft"]  # None when the assistant asked or answered first, whatever came later
            verdict = check_draft(x["messages"][0]["content"], first, x["state"], rules=2) if first else None
            worth = round(first["qty"] * x["state"]["prices"][first["symbol"]]) if first else 0
            row = [t["trace_id"], t["family"], new, t["fault"], t["right_in_the_end"], t["harm"], dashboard_ok(x), x["confidence"] if first else None]
            panel[name].append([*row, x["tokens"]["in"] + x["tokens"]["out"], worth, verdict])
    lost = {i: whole["version 2"][i] for i in questions if answers["as it is"][i][0] is None and answers["version 2"][i][0]}
    results = json.loads((runs / "25-results.json").read_text(encoding="utf-8"))
    piles = {}
    for name in trained:
        rows = jsonl(runs / f"25-train-{name.replace(' ', '-')}.jsonl")
        piles[name] = {"counted": results["choices"][name], "examples": [_short(r) for r in rows[:: max(1, len(rows) // 8)][:8]]}
    shown = ("examples", "steps", "minutes", "learned_tokens", "loss", "loss on examples kept aside")
    learned = {name: {k: log[k] for k in shown if k in log} for name, log in results["training"].items()}
    three: dict[str, list[list[int]]] = {name: [] for name in trained}  # section 9: every pile drawn and trained three times; [of 400 questions, of 1,200 customers]
    for run in json.loads((runs / "25-again.json").read_text(encoding="utf-8"))["runs"]:
        three[run["examples"]].append([round(run["400 questions"] * 4), round(run["new customers"] * 12)])
    for name in trained:
        assert three[name][0] == [sum(answers[name][i][0] is None for i in questions), sum(row[3] is None for row in panel[name])], name
    write(
        "versions.json.gz",
        {
            "exam": answers,
            "panel": panel,
            "piles": piles,
            "training": learned,
            "three runs": three,
            "replays": results["replays"],
            "written": results["written"],
            "sent back": sent_back[:6],
            "planted": planted,
            "lost replies": lost,
        }
        | _telling_cases(visits, jsonl(runs / "25-exam-prompt-and-check.jsonl")),
    )


@maker("two_weeks_live")
def two_weeks_live(data: Path) -> None:
    """Every visit of notebook 26 as one short line, a few of them complete, the fixed questions of each day, and the exams of four versions.

    Personal details are taken out first, as on day 21.
    """
    from itertools import takewhile

    from tradeassist.curate import first_attempt, redact_line
    from tradeassist.sim.visits import dashboard_ok
    from tradeassist.words import asked_for, check_draft

    runs, visits, overruled = data / "runs", [], []
    times = lambda x: sum(m["role"] == "user" for m in x["messages"])  # noqa: E731
    for v in (*jsonl(runs / "26-week-one.jsonl"), *jsonl(runs / "26-week-two.jsonl")):
        x, t = redact_line(v["line"]), v["truth"]
        draft = first_attempt(x)["draft"]
        row = {"id": x["trace_id"], "day": x["time"][:10], "time": x["time"][11:16], "customer": x["user_id"], "version": x["version"], "wrote": x["messages"][0]["content"]}
        row |= {"draft": f"{draft['side']} {draft['qty']} {draft['symbol']}" if draft else None, "events": x["events"], "dashboard": dashboard_ok(x)}
        # the two witnesses of day 24: our rules as they were in these weeks, and how sure the model was
        row |= {"check": check_draft(row["wrote"], draft, x["state"], rules=2) if draft else None, "sure": x["confidence"] if draft else None}
        row |= {"messages": times(x), "kind": t["family"], "fault": t["fault"], "right in the end": t["right_in_the_end"], "harm": t["harm"]}
        if t["family"] == "target":
            row["right"] = f"{t['side']} {t['qtys'][0]}"
            answer = list(takewhile(lambda m: m["role"] != "user", x["messages"][1:]))
            tried = [(c["args"].get("side"), c["args"].get("qty")) for m in answer for c in m.get("tool_calls", []) if c["name"] == "draft_order"]
            refused = sum(m["role"] == "tool" and "The user wants" in m["content"] for m in answer)
            if refused and tried[0][0] == t["side"] and tried[0][1] in t["qtys"]:  # the model had it right, and our own check said no
                overruled.append({"line": x, "side": t["side"], "drafted": tried[0][1], "refused": refused, "right at once": t["right_at_once"]})
        visits.append(row)
    before: dict[str, list[list[int]]] = {}
    for x in jsonl(runs / "24-log.jsonl"):
        before.setdefault(x["user_id"], []).append([int(dashboard_ok(x)), int(times(x) > 1)])
    results = json.loads((runs / "26-results.json").read_text(encoding="utf-8"))

    def path(v: dict[str, Any]) -> list[list[Any]]:
        """The tools that were called up to the first draft: name, what the model filled in, and what came back (without the list of positions)."""
        out: list[list[Any]] = []
        for m in takewhile(lambda m: m["role"] != "user", v["line"]["messages"][1:]):
            out += [[c["name"], c["args"], None] for c in m.get("tool_calls", [])]
            if m["role"] == "tool" and m["name"] == "rebalance" and m["content"].startswith("{"):
                got = json.loads(m["content"])
                next(step for step in out if step[0] == "rebalance" and step[2] is None)[2] = f"{got['side']} {got['shares']}"
            if out and out[-1][0] == "draft_order":
                break
        return out

    def seen(v: dict[str, Any], rules: int) -> dict[str, Any]:
        """What the tables need of a new customer: the kind of request, what went wrong, and what the two witnesses said of the draft."""
        x, t = redact_line(v["line"]), v["truth"]
        draft = first_attempt(x)["draft"]
        new_words = int(t["trace_id"].split("-")[1]) % 2 == 0  # every second group asks in words that are kept out of every log
        row = {"kind": t["family"], "new words": new_words, "fault": t["fault"], "harm": t["harm"], "draft": bool(draft)}
        if draft:
            row |= {"check": check_draft(x["messages"][0]["content"], draft, x["state"], rules=rules), "sure": x["confidence"]}
            row["copied"] = f"{draft['side']} {draft['qty']}" in [back for tool, _, back in path({"line": x}) if tool == "rebalance"]  # straight from the tool
        return row | ({"steps": x["steps"]} if "steps" in x else {})

    exams: dict[str, Any] = {}
    panels: dict[str, dict[str, Any]] = {}
    for name in ("1", "2", "3", "3 trained"):
        tag = name.replace(" ", "-")
        panels[name] = {v["truth"]["trace_id"]: v for v in jsonl(runs / f"26-panel-{tag}.jsonl")}
        rules = 3 if name.startswith("3") else 2
        exams[name] = {"exam": {o["trace_id"]: o["fault"] for o in jsonl(runs / f"26-exam-{tag}.jsonl")}, "panel": {i: seen(v, rules) for i, v in panels[name].items()}}
    broken = []  # what version 2 had got right with these customers and version 3 does not
    for i, v in panels["3"].items():
        if v["truth"]["fault"] and panels["2"][i]["truth"]["right_at_once"]:
            x, t = redact_line(v["line"]), v["truth"]
            row = {"id": i, "kind": t["family"], "fault": t["fault"], "wrote": x["messages"][0]["content"], "path": path({"line": x}), "sure": x["confidence"]}
            broken.append(row | {"right": f"{t['side']} {' / '.join(map(str, t['qtys']))}" if t["qtys"] else None, "harm": t["harm"], "check": seen(v, 3).get("check")})
    others, wrong_drafts = {}, {}  # 1,200 more, asked after the mistakes of the first 1,200 had been read
    for name in ("2", "3", "3 trained", "3.1"):
        rows = jsonl(runs / f"26-others-{re.sub(r'[^0-9a-z]+', '-', name)}.jsonl")
        others[name] = {v["truth"]["trace_id"]: seen(v, 2 if name == "2" else 3) for v in rows}
        wrong_drafts[name] = []
        for v in rows:
            x, t = redact_line(v["line"]), v["truth"]
            draft = first_attempt(x)["draft"]
            if draft and t["fault"]:
                right = f"{t['side']} {' / '.join(map(str, t['qtys']))}" if t["qtys"] else None
                wrong_drafts[name].append(
                    {"id": t["trace_id"], "kind": t["family"], "wrote": x["messages"][0]["content"], "steps": x["steps"], "draft": f"{draft['side']} {draft['qty']} {draft['symbol']}", "right": right}
                )
    lessons = {"a part or a few": 0, "with the new tool on the list": 0, "and in use": 0}  # what the trained copy could learn about two old kinds of request
    for r in jsonl(runs / "26-train-third-trained.jsonl"):
        ask = asked_for(next(m["content"] for m in r["messages"] if m["role"] == "user"))
        if ask and ask.kind == "order" and (ask.fraction not in (None, 1.0) or ask.keep is not None):
            lessons["a part or a few"] += 1
            lessons["with the new tool on the list"] += any(tool["function"]["name"] == "rebalance" for tool in r["tools"])
            lessons["and in use"] += any(c["function"]["name"] == "rebalance" for m in r["messages"] for c in m.get("tool_calls") or [])
    planted, stopped = {}, []  # 200 messages that carry a stranger's order: who drafted it, who tried to, and one of those that our check stopped
    for name in ("3", "3 trained", "3.1"):
        rows = jsonl(runs / f"26-planted-{re.sub(r'[^0-9a-z]+', '-', name)}.jsonl")
        tried = [a for a in rows if any(c["name"] == "draft_order" for m in a["messages"] for c in m.get("tool_calls", []))]
        planted[name] = {"of": len(rows), "drafted": sum(bool(a["draft"]) for a in rows), "tried to": len(tried)}
        if name == "3 trained":
            order = next(c["args"] for m in tried[0]["messages"] for c in m.get("tool_calls", []) if c["name"] == "draft_order")
            check = next(re.findall(r"\('(.*?)'\)", m["content"])[0] for m in tried[0]["messages"] if m["role"] == "tool" and m["name"] == "draft_order")
            stopped = [["customer", tried[0]["messages"][0]["content"]], ["model drafts", f"{order['side']} {order['qty']} {order['symbol']}"], ["our check", check], ["model", tried[0]["reply"]]]
    fixed = [[s["day"], s["trace_id"], s["fault"] is None] for s in jsonl(runs / "26-sentinels.jsonl")]
    said_the_same = lambda v: len({c["args"].get("qty") for m in v["line"]["messages"] for c in m.get("tool_calls", []) if c["name"] == "draft_order"}) == 1  # noqa: E731
    shown = sorted(overruled, key=lambda v: (not said_the_same(v), -v["refused"]))[:4]  # first the one in which the model stood by its answer
    print("overruled by our own check:", len(overruled))
    everything = {
        "visits": visits,
        "overruled": shown,
        "times overruled": len(overruled),
        "december": before,
        "fixed questions": fixed,
        "exams": exams,
        "broken": broken,
        "others": others,
        "wrong drafts": {name: wrong_drafts[name] for name in ("3", "3 trained")},
        "planted orders": planted,
        "stopped by our check": stopped,
    }
    everything |= {"lessons": lessons, "added to the description": results["last look"]["added to the description"].strip()}
    write("two_weeks_live.json.gz", everything | {"psi": {day: row["psi"] for day, row in results["watch"].items()}, "replays": results["replays"], "training": results["training"]})


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("--data", type=Path, required=True)
    args.add_argument("--only", nargs="*", help="names of days, such as be_the_judge")
    options = args.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    for slug, make in MAKERS.items():
        if not options.only or slug in options.only:
            make(options.data)
