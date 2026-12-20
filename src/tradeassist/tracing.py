"""Tracing with MLflow: every graph node, chat model call and tool call becomes a span.

MLflow's LangChain integration covers LangGraph. Its spans follow the OpenTelemetry model, so the
same traces can later be exported over OTLP to any backend.
"""

from __future__ import annotations

import mlflow
from mlflow.entities import Span


def enable_tracing(tracking_uri: str, experiment: str = "tradeassist", artifact_location: str | None = None) -> None:
    """Send traces to `tracking_uri`, for example 'sqlite:////content/mlflow.db'.

    Give `artifact_location` to keep MLflow from creating an artifacts folder in the working directory.
    """
    mlflow.set_tracking_uri(tracking_uri)
    if mlflow.get_experiment_by_name(experiment) is None:
        mlflow.create_experiment(experiment, artifact_location=artifact_location)
    mlflow.set_experiment(experiment)
    mlflow.langchain.autolog()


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
