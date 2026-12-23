"""A stand-in for a model vendor's front door: an HTTP proxy that can refuse requests, and logs every one.

The product talks to it as to any OpenAI-compatible API. With `per_minute` set it answers 429 once a token bucket is
empty and says in `Retry-After` when to come back, the way hosted APIs do, so an outage drill runs against real client
behavior (retries, waits, a backup model). The log holds only what the caller's side could record: status, time,
token counts, whether the reply called a tool, and whether tool-call markup was left in the text.
"""

from __future__ import annotations

import json
import math
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

MARKUP = ("<tool_call>", "<function=")


@dataclass(frozen=True)
class Call:
    at: float  # seconds since the gateway started
    status: int
    seconds: float
    prompt_tokens: int = 0
    completion_tokens: int = 0
    tool_calls: int = 0
    markup: bool = False  # the text still holds a tool call the server should have parsed


class Gateway:
    def __init__(self, upstream: str, per_minute: float | None = None, burst: int = 5, timeout_s: float = 300) -> None:
        self.upstream, self.per_minute, self.burst, self.timeout_s = upstream, per_minute, burst, timeout_s
        self.calls: list[Call] = []
        self._lock = threading.Lock()
        self._began = self._filled = time.perf_counter()
        self._tokens = float(burst)
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), self._handler())
        self.url = f"http://127.0.0.1:{self._server.server_address[1]}"

    def __enter__(self) -> Gateway:
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *_: object) -> None:
        self._server.shutdown()
        self._server.server_close()

    def _wait_s(self) -> float:
        """0 when the request may pass (it takes a token), else the seconds until the next token."""
        if self.per_minute is None:
            return 0.0
        with self._lock:
            now = time.perf_counter()
            self._tokens = min(float(self.burst), self._tokens + (now - self._filled) * self.per_minute / 60)
            self._filled = now
            if self._tokens >= 1:
                self._tokens -= 1
                return 0.0
            return (1 - self._tokens) * 60 / self.per_minute

    def _forward(self, path: str, body: bytes) -> tuple[int, bytes]:
        request = urllib.request.Request(self.upstream + path, body, {"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=self.timeout_s) as reply:
                return int(reply.status), reply.read()
        except urllib.error.HTTPError as err:
            return err.code, err.read()
        except OSError as err:
            return 502, json.dumps({"error": {"message": str(err), "type": "server_error"}}).encode()

    def _handler(self) -> type[BaseHTTPRequestHandler]:
        gate = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: Any) -> None:
                pass

            def do_POST(self) -> None:
                start = time.perf_counter()
                body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
                wait = gate._wait_s()
                headers = {}
                if wait > 0:
                    headers["Retry-After"] = str(max(1, math.ceil(wait)))
                    error = {"message": "Rate limit reached for requests", "type": "requests"}
                    status, data = 429, json.dumps({"error": error | {"code": "rate_limit_exceeded"}}).encode()
                else:
                    status, data = gate._forward(self.path, body)
                call = _describe(start - gate._began, status, time.perf_counter() - start, data)
                with gate._lock:
                    gate.calls.append(call)
                self.send_response(status)
                for name, value in (
                    {"Content-Type": "application/json", "Content-Length": str(len(data))} | headers
                ).items():
                    self.send_header(name, value)
                self.end_headers()
                self.wfile.write(data)

        return Handler


def _describe(at: float, status: int, seconds: float, data: bytes) -> Call:
    if status != 200:
        return Call(at, status, seconds)
    reply = json.loads(data)
    usage = reply.get("usage") or {}
    message = reply["choices"][0]["message"] if reply.get("choices") else {}
    text = message.get("content") or ""
    return Call(
        at,
        status,
        seconds,
        int(usage.get("prompt_tokens") or 0),
        int(usage.get("completion_tokens") or 0),
        len(message.get("tool_calls") or []),
        any(mark in text for mark in MARKUP),
    )
