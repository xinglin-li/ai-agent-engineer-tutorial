"""Every turn leaves a trace in MLflow: graph nodes, the chat model call and the tool call."""

from collections.abc import Iterator
from pathlib import Path

import mlflow
import pytest
from langchain_core.messages import AIMessage

from tradeassist.broker import demo_broker
from tradeassist.graph import build_graph
from tradeassist.models import ScriptedChatModel
from tradeassist.session import send, thread_key
from tradeassist.tools import Context
from tradeassist.tracing import disable_tracing, enable_tracing, span_tree, traces_from_log


@pytest.fixture
def tracing(tmp_path: Path) -> Iterator[Path]:
    enable_tracing(f"sqlite:///{tmp_path.as_posix()}/mlflow.db", artifact_location=(tmp_path / "artifacts").as_uri())
    yield tmp_path
    disable_tracing()


def test_a_turn_leaves_a_trace(tracing: Path) -> None:
    call = AIMessage("", tool_calls=[{"name": "get_positions", "args": {}, "id": "call-1"}])
    model = ScriptedChatModel(responses=[call, AIMessage("You hold 50 AAPL and 20 MSFT.")])
    ctx = Context.open(demo_broker(), "northbrook", "u-alice", "ACCT-1001")
    send(build_graph(model), ctx, "c1", "What do I hold?")

    mlflow.flush_trace_async_logging()
    trace_id = mlflow.get_last_active_trace_id()
    assert trace_id is not None
    lines = span_tree(trace_id)
    tree = "\n".join(lines)
    assert lines[0].startswith("turn ")
    assert "agent" in tree
    assert "get_positions" in tree
    assert "[CHAT_MODEL]" in tree
    trace = mlflow.get_trace(trace_id)
    assert trace is not None
    assert trace.info.trace_metadata["mlflow.trace.user"] == "u-alice"
    assert trace.info.trace_metadata["mlflow.trace.session"] == thread_key(ctx, "c1")
    assert trace.info.tags["tenant"] == "northbrook"
    assert "What do I hold?" in (trace.info.request_preview or "")
    assert "You hold 50 AAPL" in (trace.info.response_preview or "")
    assert not Path("mlruns").exists()
    assert not Path("mlartifacts").exists()


LOGGED = {
    "trace_id": "tr-1",
    "time": "2026-12-14T10:15:00",
    "tenant": "northbrook",
    "user_id": "u-0001",
    "version": "4.1.0",
    "messages": [
        {"role": "user", "content": "Sell half of my Apple."},
        {"role": "assistant", "content": "", "tool_calls": [{"name": "get_positions", "args": {}}]},
        {"role": "tool", "name": "get_positions", "content": '[{"symbol": "AAPL", "qty": 100, "avg_cost": 150.0}]'},
        {
            "role": "assistant",
            "content": "",
            "tool_calls": [{"name": "draft_order", "args": {"symbol": "AAPL", "side": "sell", "qty": 60}}],
        },
        {
            "role": "tool",
            "name": "draft_order",
            "content": '{"symbol": "AAPL", "side": "sell", "qty": 60}\nAwaiting the user\'s confirmation.',
        },
        {"role": "assistant", "content": "Draft D-0001 cancelled. Nothing was sent.", "by": "code"},
        {"role": "user", "content": "No, I meant 50 shares."},
        {
            "role": "assistant",
            "content": "",
            "tool_calls": [{"name": "draft_order", "args": {"symbol": "AAPL", "side": "sell", "qty": 50}}],
        },
        {
            "role": "tool",
            "name": "draft_order",
            "content": '{"symbol": "AAPL", "side": "sell", "qty": 50}\nAwaiting the user\'s confirmation.',
        },
        {"role": "assistant", "content": "Order O-0001: sold 50 AAPL at 202.96.", "by": "code"},
    ],
    "events": ["edited", "confirmed"],
    "latency_ms": 900,
}


def test_a_conversation_from_the_log_becomes_traces_as_if_it_had_been_traced(tmp_path: Path) -> None:
    from mlflow.genai.utils.trace_utils import resolve_conversation_from_session

    mlflow.set_tracking_uri(f"sqlite:///{tmp_path.as_posix()}/mlflow.db")
    mlflow.create_experiment("from the log", artifact_location=(tmp_path / "artifacts").as_uri())
    mlflow.set_experiment("from the log")
    ids = traces_from_log(LOGGED)
    traces = [t for t in map(mlflow.get_trace, ids) if t is not None]

    assert len(traces) == 2  # one for every message of the customer
    assert {t.info.trace_metadata["mlflow.trace.session"] for t in traces} == {"tr-1"}
    assert {t.info.trace_metadata["mlflow.trace.user"] for t in traces} == {"u-0001"}
    assert [s.name for s in traces[0].data.spans if s.span_type == "TOOL"] == ["get_positions", "draft_order"]
    assert traces[0].info.timestamp_ms < traces[1].info.timestamp_ms
    said = resolve_conversation_from_session(
        traces
    )  # what a judge gets to read: no tool calls, so the draft must be in the answer
    assert [m["role"] for m in said] == ["user", "assistant", "user", "assistant"]
    assert said[0]["content"] == "Sell half of my Apple."
    assert said[1]["content"] == "[draft: sell 60 AAPL]\nDraft D-0001 cancelled. Nothing was sent."
    assert said[3]["content"] == "[draft: sell 50 AAPL]\nOrder O-0001: sold 50 AAPL at 202.96."
    clicks = [a.name for a in traces[1].info.assessments]
    assert clicks == ["edited", "confirmed"]

    with_clicks = [
        t for t in map(mlflow.get_trace, traces_from_log({**LOGGED, "trace_id": "tr-c"}, clicks=True)) if t is not None
    ]
    said = resolve_conversation_from_session(with_clicks)
    # the first draft was not clicked away: the customer wrote something else, and the draft fell with it
    assert said[1]["content"] == "[draft: sell 60 AAPL]\nDraft D-0001 cancelled. Nothing was sent."
    assert (
        said[3]["content"]
        == "[draft: sell 50 AAPL]\n[the customer pressed Confirm]\nOrder O-0001: sold 50 AAPL at 202.96."
    )
    turned_down = {
        **LOGGED,
        "trace_id": "tr-r",
        "messages": LOGGED["messages"][: LOGGED["messages"].index({"role": "user", "content": said[2]["content"]})],
        "events": ["rejected"],
    }
    (one,) = traces_from_log(turned_down, clicks=True)
    trace = mlflow.get_trace(one)
    assert trace is not None
    assert (
        trace.data.spans[0].outputs
        == "[draft: sell 60 AAPL]\n[the customer pressed Reject]\nDraft D-0001 cancelled. Nothing was sent."
    )

    nobody_clicked = {**LOGGED, "messages": LOGGED["messages"][:3], "events": []}
    for n in range(12):  # MLflow writes in the background: whoever gets an id must be able to read the trace
        (one,) = traces_from_log({**nobody_clicked, "trace_id": f"tr-{n + 2}"})
        assert mlflow.get_trace(one) is not None
