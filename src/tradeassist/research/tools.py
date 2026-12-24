"""Research tools. The first four keep the names and parameters of the public finance-agent tool schema
(the one used by Vals' Finance Agent benchmark and NVIDIA's finance agent datasets), so public task
prompts run unchanged; `get_financial_fact` and `calculate` are ours.

Everything the model cannot be trusted to set comes from the runtime context: the tenant, the as-of
date, the corpus. Filings filed after the as-of date do not exist for the agent.

`retrieve_information` has two modes. "rag" returns the best passages of the named documents with their
sources, and the agent's own model reads them; this suits small models with short contexts. "reader"
follows the public harness: the selected text and the prompt go to a separate reader model, which answers.
"""

from __future__ import annotations

import json
import re
import threading
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Literal

import numpy as np
from langchain.tools import ToolRuntime, tool
from langchain_core.messages import ToolMessage
from langchain_core.tools import BaseTool, ToolException
from langgraph.types import Command

from tradeassist.research.calc import CalcError, safe_eval
from tradeassist.research.edgar import EdgarClient
from tradeassist.research.filing_parse import parse_filing_html
from tradeassist.research.retrieve import ResearchIndex
from tradeassist.research.store import CorpusStore, ResearchChunk

KEY = re.compile(r"\{\{\s*([A-Za-z0-9_\-]+)\s*\}\}")
READER_MAX_CHARS = 120_000
MAX_RESULTS = 40


class BudgetSpent(Exception):
    """The question has used all the model calls it was given."""


class Budget:
    """The model calls one question may make, shared by every agent that works on it."""

    def __init__(self, calls: int) -> None:
        self.calls, self.used = calls, 0
        self._lock = threading.Lock()

    def left(self, keep: int = 0) -> int:
        """Calls that may still be made by an agent that has to leave `keep` of them to somebody else."""
        return self.calls - keep - self.used

    def take(self, keep: int = 0) -> None:
        """Count one call before it is made; raises when none is left."""
        with self._lock:
            if self.left(keep) <= 0:
                raise BudgetSpent(f"{self.used} of {self.calls} model calls are used, {keep} are kept back")
            self.used += 1


@dataclass
class ResearchContext:
    """Set by the serving code per task, never by the model."""

    tenant: str
    as_of: date
    store: CorpusStore
    embedder: Any  # an Embedder; typed Any because LangChain validates the context and Protocols are not classes
    edgar: EdgarClient | None = None  # online mode: fetch filings missing from the corpus
    reader: Any = None  # callable(prompt) -> str, for "reader" mode
    mode: Literal["rag", "reader"] = "rag"
    top_k: int = 6
    vector_cache: dict[str, np.ndarray] = field(default_factory=dict)  # embeddings per accession; share it across tasks
    budget: Budget | None = None  # None leaves only the step limit of each run
    keep_back: int = 0  # calls of the budget this agent may not use: they belong to whoever writes the answer

    def index_for(self, accessions: list[str]) -> ResearchIndex | None:
        """An index over the tenant-visible chunks of these filings; None when there are none."""
        chunks: list[ResearchChunk] = self.store.chunks(accessions=accessions, tenant=self.tenant)
        if not chunks:
            return None
        missing = sorted({c.accession for c in chunks} - set(self.vector_cache))
        for acc in missing:
            texts = [c.text for c in chunks if c.accession == acc]
            self.vector_cache[acc] = self.embedder.encode(texts)
        offsets = dict.fromkeys(accessions, 0)
        rows = []
        for c in chunks:
            rows.append(self.vector_cache[c.accession][offsets[c.accession]])
            offsets[c.accession] += 1
        return ResearchIndex(chunks, self.embedder, vectors=np.asarray(rows))


def _day(value: str | None) -> date | None:
    return date.fromisoformat(value) if value else None


def _what_exists(ctx: ResearchContext, ticker: str) -> str:
    """The reply to a search without results: which forms there are, so the next search is not another guess."""
    dates: dict[str, list[date]] = {}
    for f in ctx.store.filings(ticker, as_of=ctx.as_of, tenant=ctx.tenant):
        dates.setdefault(f.form, []).append(f.filed)
    if not dates:
        return f"No filings match. There are no filings for {ticker.upper()}."
    forms = ", ".join(f"{form} ({len(d)}, filed {min(d)} to {max(d)})" for form, d in sorted(dates.items()))
    return f"No filings match. For {ticker.upper()} there are: {forms}."


@tool
def sec_filing_search(
    ticker: str,
    runtime: ToolRuntime[ResearchContext],
    form_types: list[str] | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> str:
    """Search SEC EDGAR for a company's filings by stock ticker. Returns filing metadata, newest first: filing_url,
    form, filing date and report date (not the filing text). Narrow it with form_types (e.g. ['10-K']),
    start_date and end_date (YYYY-MM-DD). Both filter by filing date, and a 10-K is filed one to three months after
    its fiscal year ends."""
    ctx = runtime.context
    try:
        found = ctx.store.filings(
            ticker, form_types, _day(start_date), _day(end_date), as_of=ctx.as_of, tenant=ctx.tenant
        )
    except ValueError as err:
        raise ToolException(str(err)) from err
    if not found:
        return _what_exists(ctx, ticker)
    return json.dumps(
        [
            {
                "filing_url": f.url,
                "form": f.form,
                "filing_date": f.filed.isoformat(),
                "report_date": f.report_date.isoformat() if f.report_date else None,
                "ticker": f.ticker,
            }
            for f in found[:MAX_RESULTS]
        ]
    )


@tool
def parse_html_page(url: str, key: str, runtime: ToolRuntime[ResearchContext]) -> Command[None]:
    """Fetch a filing by URL, parse it to plain text and save it in this conversation's data storage under `key`.
    Returns the document length and its sections with character ranges, for use with retrieve_information."""
    ctx = runtime.context
    ref = ctx.store.filing_by_url(url, tenant=ctx.tenant)
    if ref is None and ctx.edgar is not None:  # online mode: fetch, parse and keep a filing the corpus lacks
        if ctx.store.read_only:
            raise ToolException("online mode needs a writable corpus; this one is open read-only")
        try:
            html = ctx.edgar.get(url).decode("utf-8", "replace")
        except Exception as err:  # network or HTTP failure: tell the model, do not crash the run
            raise ToolException(f"could not fetch {url}: {err}") from err
        ref = ctx.edgar.filing_for_url(url)
        if ref is not None and ref.filed <= ctx.as_of:
            ctx.store.add_filing(ref, parse_filing_html(html, ref.form))
    if ref is None or ref.filed > ctx.as_of:
        raise ToolException(f"{url} is not available in the corpus (as of {ctx.as_of.isoformat()})")
    text = ctx.store.document_text(ref.accession, tenant=ctx.tenant) or ""
    merged: dict[str, dict[str, int]] = {}
    for c in ctx.store.chunks(accessions=[ref.accession], tenant=ctx.tenant):
        span = merged.setdefault(c.section, {"start": c.start, "end": c.end})
        span["start"], span["end"] = min(span["start"], c.start), max(span["end"], c.end)
    summary = {
        "key": key,
        "ticker": ref.ticker,
        "form": ref.form,
        "filing_date": ref.filed.isoformat(),
        "characters": len(text),
        "sections": [{"section": k, **v} for k, v in merged.items()],
    }
    message = ToolMessage(json.dumps(summary), tool_call_id=runtime.tool_call_id or "")
    return Command(update={"docs": {key: ref.accession}, "messages": [message]})


@tool
def retrieve_information(
    prompt: str,
    runtime: ToolRuntime[ResearchContext],
    input_character_ranges: list[dict[str, Any]] | None = None,
) -> str:
    """Answer a prompt from documents saved with parse_html_page. The prompt MUST name at least one storage key as
    {{key_name}}, e.g. 'What was the effective tax rate in 2023? {{lw_10k}}'. Optionally pass
    input_character_ranges: objects with 'key', 'start' (inclusive) and 'end' (exclusive) to use only part of a
    document."""
    ctx = runtime.context
    stored: dict[str, str] = runtime.state.get("docs", {}) or {}
    keys = KEY.findall(prompt)
    if not keys:  # named in the other parameter, or the only saved document: nothing to guess
        ranged = [str(r["key"]) for r in input_character_ranges or [] if isinstance(r, dict) and r.get("key") in stored]
        keys = list(dict.fromkeys(ranged)) or (list(stored) if len(stored) == 1 else [])
        prompt = " ".join([prompt, *("{{" + k + "}}" for k in keys)])
    if not keys and not stored:
        raise ToolException("no document is saved yet; save one first with parse_html_page(url, key)")
    if not keys:  # say what can be named and how: the bare rule left small models repeating the same call
        example = "{{" + min(stored) + "}}"
        raise ToolException(
            f"add the key of a saved document to the prompt, such as {example}; saved keys: {sorted(stored)}"
        )
    unknown = [k for k in keys if k not in stored]
    if unknown:
        raise ToolException(f"unknown key(s) {unknown}; saved keys: {sorted(stored)}")
    accessions = [stored[k] for k in keys]
    if ctx.mode == "reader":
        if ctx.reader is None:
            raise ToolException("no reader model is configured")
        ranges = {r["key"]: (int(r["start"]), int(r["end"])) for r in input_character_ranges or []}
        filled = prompt
        for k in keys:
            text = ctx.store.document_text(stored[k], tenant=ctx.tenant)
            if text is None:
                raise ToolException(f"the document saved as {k!r} is not available")
            lo, hi = ranges.get(k, (0, len(text)))
            filled = filled.replace("{{" + k + "}}", text[lo:hi][:READER_MAX_CHARS])
        return str(ctx.reader(filled))
    query = KEY.sub(" ", prompt).strip()
    index = ctx.index_for(accessions)
    if index is None:
        return "No passages are available for these documents."
    hits = index.search(query, tenant=ctx.tenant, as_of=ctx.as_of, k=ctx.top_k)
    if not hits:
        return "No matching passages."
    urls = {f.accession: f.url for f in ctx.store.filings(tenant=ctx.tenant) if f.accession in accessions}
    blocks = [
        f"[{i}] source: {c.ticker} {c.form} filed {c.filed.isoformat()}, {c.section}, characters {c.start}-{c.end}, "
        f"{urls.get(c.accession, '')}\n{c.text}"
        for i, (c, _) in enumerate(hits, 1)
    ]
    return "\n\n".join(blocks)


@tool
def get_financial_fact(ticker: str, concept: str, runtime: ToolRuntime[ResearchContext], annual: bool = True) -> str:
    """Look up a reported XBRL financial value for a company, by tag (e.g. 'Revenues', 'NetIncomeLoss') or by a
    phrase (e.g. 'net income'). Returns recent periods as the latest filing by the current date reports them, with filing
    dates and accession numbers; annual=False gives quarterly values."""
    ctx = runtime.context
    matches = ctx.store.find_concepts(ticker, concept)
    if not matches:
        similar = ctx.store.similar_concepts(ticker, concept)
        hint = f"; tags this company reports with a similar name: {similar}" if similar else ""
        raise ToolException(f"no XBRL concept matching {concept!r} for {ticker}{hint}")
    for tag, label in matches:
        # as the latest filing by the current date shows them; durations (income, cash flow), then dates (balance sheet)
        periods = ctx.store.series(
            ticker, tag, annual=annual, as_of=ctx.as_of, first_reported=False
        ) or ctx.store.series(ticker, tag, instant=True, as_of=ctx.as_of, first_reported=False)
        if periods:
            return json.dumps(
                {
                    "ticker": ticker.upper(),
                    "concept": tag,
                    "label": label,
                    "unit": periods[0].unit,
                    "periods": [
                        {
                            "start": p.start.isoformat() if p.start else None,
                            "end": p.end.isoformat(),
                            "value": p.value,
                            "filed": p.filed.isoformat(),
                            "accession": p.accession,
                        }
                        for p in periods
                    ],
                    "other_matches": [t for t, _ in matches if t != tag][:5],
                }
            )
    raise ToolException(f"no values reported by {ctx.as_of.isoformat()} for {[t for t, _ in matches]}")


@tool
def calculate(expression: str) -> str:
    """Evaluate an arithmetic expression, e.g. '(772.9 + 460.6) / 2' or 'round((18.2 - 26.3) * 100)'.
    Allowed: numbers, + - * / // % **, parentheses, abs, round, min, max, sum, sqrt, log, exp."""
    try:
        return repr(safe_eval(expression))
    except CalcError as err:
        raise ToolException(str(err)) from err


@tool
def submit_final_result(final_result: str, runtime: ToolRuntime[ResearchContext]) -> Command[None]:
    """Submit the final answer, with reasoning, calculations and sources. The user sees only what is submitted."""
    message = ToolMessage("Final result submitted.", tool_call_id=runtime.tool_call_id or "")
    return Command(update={"final": final_result, "messages": [message]})


RESEARCH_TOOLS: list[BaseTool] = [
    sec_filing_search,
    parse_html_page,
    retrieve_information,
    get_financial_fact,
    calculate,
    submit_final_result,
]
