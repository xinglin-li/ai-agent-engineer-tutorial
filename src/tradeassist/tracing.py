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
from collections.abc import Callable, Iterator
from typing import TYPE_CHECKING, Any

import mlflow
from mlflow.entities import Span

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
