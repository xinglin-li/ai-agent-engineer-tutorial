"""Tracing with MLflow: every graph node, chat model call and tool call becomes a span.

MLflow's LangChain integration covers LangGraph. Its spans follow the OpenTelemetry model, so the
same traces can later be exported over OTLP to any backend.

Each turn is wrapped in a root span that records who asked: the tenant as a tag, and the user and the
conversation in MLflow's standard user and session fields, so traces can be filtered per user or per
conversation. The identity comes from the session's context, not from anything the model wrote.

With a `Deployment` (see `registry.py`), every trace also names the models it used: a `model.<role>` tag per
role (name@version, searchable), the model's name, version, base model and base revision on every chat-model span
and on the tool spans that use a model, and a link to the deployment's application version.
"""

from __future__ import annotations

import contextlib
import json
from collections.abc import Callable, Iterator
from datetime import datetime
from typing import TYPE_CHECKING, Any

import mlflow
from mlflow.entities import AssessmentSource, Span

if TYPE_CHECKING:
    from tradeassist.registry import Deployment
    from tradeassist.tools import Context

_enabled = False
_deployment: Deployment | None = None


def enable_tracing(
    tracking_uri: str,
    experiment: str = "tradeassist",
    artifact_location: str | None = None,
    deployment: Deployment | None = None,
) -> None:
    """Send traces to `tracking_uri`, for example 'sqlite:////content/mlflow.db'.

    Give `artifact_location` to keep MLflow from creating an artifacts folder in the working directory, and a
    `deployment` to record which model versions every trace used.
    """
    mlflow.set_tracking_uri(tracking_uri)
    if mlflow.get_experiment_by_name(experiment) is None:
        mlflow.create_experiment(experiment, artifact_location=artifact_location)
    active = mlflow.set_experiment(experiment)
    mlflow.langchain.autolog()
    global _enabled, _deployment
    _enabled, _deployment = True, deployment
    if deployment is not None:
        mlflow.tracing.configure(span_processors=[deployment.span_processor()])
        deployment.activate(active.experiment_id)


def disable_tracing() -> None:
    global _enabled, _deployment
    if _deployment is not None:
        mlflow.tracing.configure(span_processors=[])
        mlflow.clear_active_model()
    _enabled, _deployment = False, None
    mlflow.langchain.autolog(disable=True)


@contextlib.contextmanager
def task_span(
    name: str, inputs: dict[str, Any], tags: dict[str, str] | None = None, **trace_fields: Any
) -> Iterator[Callable[[dict[str, Any]], None]]:
    """A root span for one unit of work (a turn, a research task) with the deployment's model tags.

    Yields a function that records the outputs. Both are no-ops when tracing is off.
    """
    if not _enabled:
        yield lambda outputs: None
        return
    with mlflow.start_span(name, span_type="AGENT") as span:
        span.set_inputs(inputs)
        model_tags = _deployment.trace_tags() if _deployment is not None else {}
        mlflow.update_current_trace(tags={**(tags or {}), **model_tags}, **trace_fields)
        yield span.set_outputs


@contextlib.contextmanager
def turn_span(
    ctx: Context, session_id: str, inputs: dict[str, Any], name: str = "turn"
) -> Iterator[Callable[[dict[str, Any]], None]]:
    """A root span for one turn, carrying the tenant, the user and the conversation.

    Yields a function that records the turn's outputs. Both are no-ops when tracing is off.
    """
    with task_span(name, inputs, tags={"tenant": ctx.tenant_id}, user=ctx.user_id, session_id=session_id) as record:
        yield record


def _seen(message: dict[str, Any]) -> str:
    """What the customer sees of a message in the log. A draft is a card on the screen, here one line in brackets."""
    text = str(message["content"])
    if message["role"] == "assistant":
        return text
    if message.get("name") == "draft_order" and text.startswith("{"):
        draft = json.JSONDecoder().raw_decode(text)[0]
        return f"[draft: {draft['side']} {draft['qty']} {draft['symbol']}]"
    return ""


def traces_from_log(line: dict[str, Any], *, clicks: bool = False) -> list[str]:
    """Write one conversation of the log (sim/visits.py) into MLflow as if it had been traced, and return the ids of its traces.

    One trace for every message of the customer with the tool calls inside; the conversation is the session. What the customer
    clicked is kept as feedback on the last trace, and a judge that reads the conversation does not get to see that. With
    `clicks` it also stands in the text, between the draft and what our code answered. The log knows only when the conversation
    began, so the messages are put one minute apart.
    """
    pressed = next((b for e, b in (("confirmed", "Confirm"), ("rejected", "Reject")) if e in line["events"]), None)
    turns: list[list[dict[str, Any]]] = []
    for message in line["messages"]:
        if message["role"] == "user":
            turns.append([])
        turns[-1].append(message)
    began = int(datetime.fromisoformat(line["time"]).timestamp() * 1e9)
    took = int(line["latency_ms"] * 1e6) // len(turns)
    ids = []
    for n, (asked, *rest) in enumerate(turns):
        at = began + n * 60 * 10**9
        turn = mlflow.start_span_no_context(
            "turn",
            span_type="AGENT",
            inputs={"messages": [{"role": "user", "content": asked["content"]}]},
            tags={"tenant": line["tenant"], "version": line["version"]},
            metadata={"mlflow.trace.session": line["trace_id"], "mlflow.trace.user": line["user_id"]},
            start_time_ns=at,
        )
        results = iter([m for m in rest if m["role"] == "tool"])
        for call in [c for m in rest for c in m.get("tool_calls", ())]:
            tool = mlflow.start_span_no_context(
                call["name"], span_type="TOOL", parent_span=turn, inputs=call["args"], start_time_ns=at
            )
            tool.end(outputs=next(results, {}).get("content"), end_time_ns=at + took)
        seen = [_seen(m) for m in rest]
        if (
            clicks and pressed and n == len(turns) - 1
        ):  # before the last message nothing was clicked: the customer wrote on
            seen.insert(
                next(i for i, m in enumerate(rest) if m.get("by") == "code"), f"[the customer pressed {pressed}]"
            )
        turn.end(outputs="\n".join(filter(None, seen)), end_time_ns=at + took)
        ids.append(turn.trace_id)
    mlflow.flush_trace_async_logging()  # it writes in the background; an id that is returned here can be read
    for event in line["events"]:
        source = AssessmentSource(source_type="HUMAN", source_id=line["user_id"])
        mlflow.log_feedback(trace_id=ids[-1], name=event, value=True, source=source)
    return ids


def span_tree(trace_id: str) -> list[str]:
    """One line per span, indented by depth, in start order: '  get_positions [TOOL]'."""
    trace = mlflow.get_trace(trace_id)
    if trace is None:
        return []
    spans = sorted(trace.data.spans, key=lambda s: s.start_time_ns)
    children: dict[str | None, list[Span]] = {}
    for span in spans:
        children.setdefault(span.parent_id, []).append(span)
    lines: list[str] = []

    def walk(parent: str | None, depth: int) -> None:
        for span in children.get(parent, []):
            lines.append(f"{'  ' * depth}{span.name} [{span.span_type}]")
            walk(span.span_id, depth + 1)

    walk(None, 0)
    return lines
