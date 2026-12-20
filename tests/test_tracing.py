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
from tradeassist.tracing import disable_tracing, enable_tracing, span_tree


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
