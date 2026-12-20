"""Research tools: public finance-agent schema plus facts and a calculator; point in time and storage keys."""

import json
import operator
from datetime import date
from typing import Annotated, Any, TypedDict

import pytest
from langchain_core.messages import AIMessage, AnyMessage, ToolMessage
from langchain_core.utils.function_calling import convert_to_openai_tool
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from tradeassist.rag.dense import FakeEmbedder
from tradeassist.research.calc import CalcError, safe_eval
from tradeassist.research.edgar import FilingRef
from tradeassist.research.filing_parse import ParsedFiling, Section
from tradeassist.research.store import CorpusStore
from tradeassist.research.tools import RESEARCH_TOOLS, ResearchContext


def merge(a: dict[str, str] | None, b: dict[str, str] | None) -> dict[str, str]:
    return {**(a or {}), **(b or {})}


class _State(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    docs: Annotated[dict[str, str], merge]
    final: Annotated[str | None, lambda a, b: b if b is not None else a]


def _store() -> CorpusStore:
    store = CorpusStore()
    for year, filed in ((2024, date(2024, 11, 1)), (2025, date(2025, 10, 31))):
        body = f"Item 7. Management's Discussion\nNet sales in fiscal {year} were driven by iPhone and Services. " * 20
        body += f"\nThe effective tax rate for {year} was {14 + year - 2024}.5%.\n"
        ref = FilingRef(
            "0000320193", "AAPL", "10-K", f"acc-{year}", filed, date(year, 9, 27), "d.htm", f"https://sec/{year}.htm"
        )
        store.add_filing(ref, ParsedFiling(body, [Section("7", "Item 7. Management's Discussion", 0, len(body))], []))
    store.add_facts(
        "0000320193",
        "AAPL",
        {
            "facts": {
                "us-gaap": {
                    "Revenues": {
                        "label": "Revenues",
                        "units": {
                            "USD": [
                                {
                                    "start": "2023-10-01",
                                    "end": "2024-09-28",
                                    "val": 391e9,
                                    "accn": "acc-2024",
                                    "fy": 2024,
                                    "fp": "FY",
                                    "form": "10-K",
                                    "filed": "2024-11-01",
                                },
                                {
                                    "start": "2024-09-29",
                                    "end": "2025-09-27",
                                    "val": 416e9,
                                    "accn": "acc-2025",
                                    "fy": 2025,
                                    "fp": "FY",
                                    "form": "10-K",
                                    "filed": "2025-10-31",
                                },
                            ]
                        },
                    }
                }
            }
        },
    )
    return store


def _ctx(as_of: date, **kw: Any) -> ResearchContext:
    return ResearchContext(tenant="northbrook", as_of=as_of, store=_store(), embedder=FakeEmbedder(64), **kw)


def _run(
    calls: list[tuple[str, dict[str, Any]]], ctx: ResearchContext, docs: dict[str, str] | None = None
) -> dict[str, Any]:
    graph = StateGraph(_State, context_schema=ResearchContext)
    graph.add_node("tools", ToolNode(RESEARCH_TOOLS, handle_tool_errors=True))
    graph.add_edge(START, "tools")
    graph.add_edge("tools", END)
    message = AIMessage("", tool_calls=[{"name": n, "args": a, "id": f"call-{i}"} for i, (n, a) in enumerate(calls)])
    out: dict[str, Any] = graph.compile().invoke(
        {"messages": [message], "docs": docs or {}, "final": None}, context=ctx
    )
    return out


def _replies(out: dict[str, Any]) -> list[str]:
    return [str(m.content) for m in out["messages"] if isinstance(m, ToolMessage)]


def test_schema_matches_the_public_finance_agent_and_hides_context() -> None:
    names = {t.name for t in RESEARCH_TOOLS}
    assert {"sec_filing_search", "parse_html_page", "retrieve_information", "submit_final_result"} <= names
    for tool in RESEARCH_TOOLS:
        schema = json.dumps(convert_to_openai_tool(tool))
        assert "runtime" not in schema and "tenant" not in schema, tool.name
    search = convert_to_openai_tool(next(t for t in RESEARCH_TOOLS if t.name == "sec_filing_search"))
    assert set(search["function"]["parameters"]["properties"]) == {"ticker", "form_types", "start_date", "end_date"}


def test_search_hides_filings_after_the_as_of_date() -> None:
    reply = _replies(_run([("sec_filing_search", {"ticker": "AAPL", "form_types": ["10-K"]})], _ctx(date(2025, 4, 7))))[
        0
    ]
    filings = json.loads(reply)
    assert [f["filing_url"] for f in filings] == ["https://sec/2024.htm"]


def test_parse_stores_a_key_and_unknown_urls_fail_softly() -> None:
    ctx = _ctx(date(2025, 12, 31))
    out = _run([("parse_html_page", {"url": "https://sec/2025.htm", "key": "aapl_10k"})], ctx)
    assert out["docs"] == {"aapl_10k": "acc-2025"}
    assert "Item 7" in _replies(out)[0]
    missing = _replies(_run([("parse_html_page", {"url": "https://sec/nope.htm", "key": "x"})], ctx))[0]
    assert "not available" in missing.lower()


def test_retrieve_in_rag_mode_returns_sourced_passages() -> None:
    ctx = _ctx(date(2025, 12, 31))
    out = _run(
        [("retrieve_information", {"prompt": "What was the effective tax rate? {{aapl_10k}}"})],
        ctx,
        docs={"aapl_10k": "acc-2025"},
    )
    reply = _replies(out)[0]
    assert "15.5%" in reply and "AAPL 10-K filed 2025-10-31" in reply and "https://sec/2025.htm" in reply
    unknown = _replies(
        _run([("retrieve_information", {"prompt": "Tax rate? {{other}}"})], ctx, docs={"aapl_10k": "acc-2025"})
    )[0]
    assert "other" in unknown and "aapl_10k" in unknown


def test_retrieve_in_reader_mode_sends_the_selected_range() -> None:
    seen: list[str] = []

    def reader(prompt: str) -> str:
        seen.append(prompt)
        return "reader answer"

    ctx = _ctx(date(2025, 12, 31), mode="reader", reader=reader)
    text = ctx.store.document_text("acc-2025") or ""
    start = text.index("The effective tax rate")
    args = {"prompt": "Rate? {{k}}", "input_character_ranges": [{"key": "k", "start": start, "end": start + 40}]}
    reply = _replies(_run([("retrieve_information", args)], ctx, docs={"k": "acc-2025"}))[0]
    assert reply == "reader answer"
    assert seen and "The effective tax rate for 2025" in seen[0] and "Net sales" not in seen[0]


def test_financial_facts_are_first_reported_as_of_the_date() -> None:
    reply = _replies(_run([("get_financial_fact", {"ticker": "AAPL", "concept": "revenue"})], _ctx(date(2025, 4, 7))))[
        0
    ]
    data = json.loads(reply)
    assert data["concept"] == "Revenues" and [p["value"] for p in data["periods"]] == [391e9]


def test_calculator_and_submit() -> None:
    assert safe_eval("(772.9 + 460.6) / 2") == pytest.approx(616.75)
    assert safe_eval("1,233.5 * 2") == pytest.approx(2467.0)
    assert safe_eval("round((18.2 - 26.3) * 100)") == -810
    for bad in ("__import__('os')", "a.b", "open('x')", "2 ** 10000", "[x for x in range(9)]"):
        with pytest.raises(CalcError):
            safe_eval(bad)
    out = _run(
        [("calculate", {"expression": "391 / 416 - 1"}), ("submit_final_result", {"final_result": "Done."})],
        _ctx(date(2025, 12, 31)),
    )
    assert out["final"] == "Done."
    assert _replies(out)[0].startswith("-0.06")
    assert operator.contains(_replies(out)[1].lower(), "submitted")


def test_balance_sheet_facts_are_found_too() -> None:
    ctx = _ctx(date(2025, 12, 31))
    ctx.store.add_facts(
        "0000320193",
        "AAPL",
        {
            "facts": {
                "us-gaap": {
                    "AssetsCurrent": {
                        "label": "Assets, Current",
                        "units": {
                            "USD": [
                                {
                                    "end": "2025-09-27",
                                    "val": 150e9,
                                    "accn": "acc-2025",
                                    "fy": 2025,
                                    "fp": "FY",
                                    "form": "10-K",
                                    "filed": "2025-10-31",
                                },
                            ]
                        },
                    }
                }
            }
        },
    )
    reply = _replies(_run([("get_financial_fact", {"ticker": "AAPL", "concept": "current assets"})], ctx))[0]
    data = json.loads(reply)
    assert (
        data["concept"] == "AssetsCurrent"
        and data["periods"][0]["value"] == 150e9
        and data["periods"][0]["start"] is None
    )
