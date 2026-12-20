"""Every turn leaves a trace in MLflow: graph nodes, the chat model call and the tool call."""

from collections.abc import Iterator
from pathlib import Path

import mlflow
import pytest
from langchain_core.messages import AIMessage

from tradeassist.broker import demo_broker
from tradeassist.graph import build_graph
from tradeassist.models import ScriptedChatModel
from tradeassist.session import send
from tradeassist.tools import Context
from tradeassist.tracing import enable_tracing, span_tree


@pytest.fixture
def tracing(tmp_path: Path) -> Iterator[Path]:
    enable_tracing(f"sqlite:///{tmp_path.as_posix()}/mlflow.db", artifact_location=(tmp_path / "artifacts").as_uri())
    yield tmp_path
    mlflow.langchain.autolog(disable=True)


def test_a_turn_leaves_a_trace(tracing: Path) -> None:
    call = AIMessage("", tool_calls=[{"name": "get_positions", "args": {}, "id": "call-1"}])
    model = ScriptedChatModel(responses=[call, AIMessage("You hold 50 AAPL and 20 MSFT.")])
    send(build_graph(model), "t-1", "What do I hold?", Context("ACCT-1001", demo_broker()))

    mlflow.flush_trace_async_logging()
    trace_id = mlflow.get_last_active_trace_id()
    assert trace_id is not None
    tree = "\n".join(span_tree(trace_id))
    assert "agent" in tree
    assert "get_positions" in tree
    assert "[CHAT_MODEL]" in tree
    assert not Path("mlruns").exists()
    assert not Path("mlartifacts").exists()
