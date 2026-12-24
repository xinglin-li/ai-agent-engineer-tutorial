"""In-process tools: identity comes from the runtime context, drafts land in graph state."""

import json
from typing import Annotated, Any, TypedDict

import pytest
from langchain_core.messages import AIMessage, AnyMessage, ToolMessage
from langchain_core.utils.function_calling import convert_to_openai_tool
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from tradeassist.broker import demo_broker
from tradeassist.tools import ALL_TOOLS, Context


class _State(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    draft: dict[str, object] | None


def _run(name: str, args: dict[str, Any]) -> dict[str, Any]:
    graph = StateGraph(_State, context_schema=Context)
    graph.add_node("tools", ToolNode(ALL_TOOLS, handle_tool_errors=True))
    graph.add_edge(START, "tools")
    graph.add_edge("tools", END)
    call = AIMessage("", tool_calls=[{"name": name, "args": args, "id": "call-1"}])
    result: dict[str, Any] = graph.compile().invoke(
        {"messages": [call], "draft": None}, context=Context.open(demo_broker(), "northbrook", "u-alice", "ACCT-1001")
    )
    return result


def test_no_tool_exposes_an_account_argument() -> None:
    for tool in ALL_TOOLS:
        schema = json.dumps(convert_to_openai_tool(tool)).lower()  # exactly what the model is sent
        assert "account" not in schema, tool.name
        assert "runtime" not in schema, tool.name


def test_tools_run_through_toolnode() -> None:
    result = _run("get_positions", {})
    reply = result["messages"][-1]
    assert isinstance(reply, ToolMessage)
    assert "AAPL" in reply.content


def test_draft_order_updates_state() -> None:
    result = _run("draft_order", {"symbol": "NVDA", "side": "buy", "qty": 10})
    assert result["draft"]["draft_id"] == "D-0001"
    assert "Awaiting the user's confirmation." in result["messages"][-1].content


def test_bad_draft_becomes_error_message() -> None:
    result = _run("draft_order", {"symbol": "NVDA", "side": "buy", "qty": 0})
    reply = result["messages"][-1]
    assert reply.status == "error"
    assert "quantity must be positive" in reply.content
    assert result["draft"] is None


def test_context_open_checks_the_grant() -> None:
    with pytest.raises(PermissionError):
        Context.open(demo_broker(), "northbrook", "u-bob", "ACCT-1001")


def test_vllm_chat_model_can_turn_thinking_off() -> None:
    from tradeassist.models import vllm_chat_model

    off = vllm_chat_model("http://localhost:8000/v1", model="Qwen/Qwen3.5-4B", thinking=False)
    assert off.extra_body == {"chat_template_kwargs": {"enable_thinking": False}}
    assert vllm_chat_model("http://localhost:8000/v1").extra_body is None


def test_vllm_chat_model_can_limit_the_length_of_a_reply() -> None:
    from tradeassist.models import vllm_chat_model

    limited = vllm_chat_model("http://localhost:8000/v1", model="m", max_tokens=4096)
    assert limited._get_request_payload("hi")["max_completion_tokens"] == 4096
    assert "max_completion_tokens" not in vllm_chat_model("http://localhost:8000/v1")._get_request_payload("hi")


def test_vllm_chat_model_passes_chat_template_kwargs() -> None:
    from tradeassist.models import vllm_chat_model

    muse = vllm_chat_model("http://x/v1", model="m", template_kwargs={"reasoning_effort": "low"})
    assert muse.extra_body == {"chat_template_kwargs": {"reasoning_effort": "low"}}
    both = vllm_chat_model("http://x/v1", model="m", thinking=False, template_kwargs={"tool_format": "json"})
    assert both.extra_body == {"chat_template_kwargs": {"enable_thinking": False, "tool_format": "json"}}
