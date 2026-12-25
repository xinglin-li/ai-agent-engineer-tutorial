"""Helpers for the notebooks of the days: open a sample data file, show records as a table, show a piece of the source code."""

from __future__ import annotations

import gzip
import html
import inspect
import json
import textwrap
from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from tradeassist.graph import TradeGraph
    from tradeassist.tools import Context

DOTS = {"good": "🟢", "bad": "🔴", "look": "🟡", "other": "🔵", "": ""}


def _data_folder() -> Path:
    for place in (here := Path.cwd(), *here.parents):
        if (place / "days" / "data").is_dir():
            return place / "days" / "data"
    raise FileNotFoundError("no days/data folder here: start the notebook inside the project folder")


def load(name: str) -> Any:
    """Read a file from days/data. `.json` holds one object; `.jsonl` holds one record per line, returned as a list."""
    path = _data_folder() / name
    if not path.exists():
        there = ", ".join(sorted(p.name for p in path.parent.iterdir()))
        raise FileNotFoundError(f"{name} is not in days/data; it holds: {there}")
    raw = path.read_bytes()
    text = (gzip.decompress(raw) if name.endswith(".gz") else raw).decode("utf-8")
    if ".jsonl" in name:
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    return json.loads(text)


class Table:
    """Rows shown as an HTML table in a notebook and as plain text anywhere else."""

    def __init__(self, head: Sequence[str], rows: Sequence[Sequence[Any]], colors: Sequence[str]) -> None:
        self.head, self.rows, self.colors = head, rows, colors

    def _repr_html_(self) -> str:
        cell = "text-align:left;vertical-align:top;white-space:pre-wrap;max-width:560px"
        marked = any(self.colors)  # only then is there a narrow first column with the dots
        top = ("<th></th>" if marked else "") + "".join(f'<th style="{cell}">{html.escape(h)}</th>' for h in self.head)
        body = ""
        for row, color in zip(self.rows, self.colors, strict=True):
            dot = f"<td>{DOTS[color]}</td>" if marked else ""
            body += f"<tr>{dot}" + "".join(f'<td style="{cell}">{html.escape(str(v))}</td>' for v in row) + "</tr>"
        return f"<table><thead><tr>{top}</tr></thead><tbody>{body}</tbody></table>"

    def __repr__(self) -> str:
        return "\n".join(" | ".join(map(str, r)) for r in [self.head, *self.rows])


def table(head: Sequence[str], rows: Sequence[Sequence[Any]], colors: Sequence[str] | None = None) -> Table:
    """`colors` puts a small dot in front of a row: "good" (green), "bad" (red), "look" (yellow), "other" (blue) or ""."""
    return Table(head, rows, colors if colors is not None else [""] * len(rows))


def excerpt(code: Any, start: str, stop: str | None = None) -> str:
    """The part of a module's, a function's or a file's source from the line with `start` up to the line with `stop`."""
    lines = (code.read_text(encoding="utf-8") if isinstance(code, Path) else inspect.getsource(code)).splitlines()
    first = next((i for i, line in enumerate(lines) if start in line), None)
    if first is None:
        raise ValueError(f"{start!r} is not in the source any more")
    last = len(lines)
    if stop is not None:
        last = next((i for i in range(first + 1, len(lines)) if stop in lines[i]), len(lines))
    return textwrap.dedent("\n".join(lines[first:last])).rstrip()


def conversation(
    graph: TradeGraph, ctx: Context, chat: str, names: tuple[str, str, str, str] = ("customer", "model", "tool", "code")
) -> Table:
    """Every message of a conversation in order: who wrote it and what it says. A tool call is shown as the call."""
    from tradeassist.session import thread_key

    state = graph.get_state({"configurable": {"thread_id": thread_key(ctx, chat)}})
    rows = []
    for message in state.values.get("messages", []):
        calls = getattr(message, "tool_calls", None) or []
        said = [f"{c['name']}({', '.join(f'{k}={v!r}' for k, v in c['args'].items())})" for c in calls]
        kind = {"human": 0, "ai": 1, "tool": 2}[message.type]
        if message.response_metadata.get("written_by") == "code":
            kind = 3
        rows.append([names[kind], ", ".join(said) or str(message.text)])
    return table(["", ""], rows)
