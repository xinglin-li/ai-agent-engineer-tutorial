"""The stand-in vendor gateway: it forwards, refuses above its rate, and logs what a caller could know."""

import json
import threading
import urllib.error
import urllib.request
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import pytest
from openai import RateLimitError

from tradeassist.graph import build_graph
from tradeassist.models import vllm_chat_model, with_backup
from tradeassist.sim.gateway import Gateway
from tradeassist.sim.population import make_population
from tradeassist.sim.runner import run_day


class _Model(BaseHTTPRequestHandler):
    reply = "Hello."

    def log_message(self, format: str, *args: Any) -> None:
        pass

    def do_POST(self) -> None:
        self.rfile.read(int(self.headers["Content-Length"]))
        choice = {"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": self.reply}}
        usage = {"prompt_tokens": 7, "completion_tokens": 2, "total_tokens": 9}
        body = json.dumps({"id": "1", "object": "chat.completion", "created": 1, "model": "m", "choices": [choice]})
        data = json.dumps(json.loads(body) | {"usage": usage}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


@pytest.fixture
def upstream() -> Iterator[str]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Model)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()


def test_it_forwards_and_logs(upstream: str) -> None:
    with Gateway(upstream) as gate:
        reply = vllm_chat_model(f"{gate.url}/v1", model="m").invoke("hi")
    assert reply.content == "Hello."
    (call,) = gate.calls
    assert (call.status, call.prompt_tokens, call.completion_tokens, call.tool_calls) == (200, 7, 2, 0)
    assert call.seconds > 0 and not call.markup


def test_it_refuses_above_the_rate_and_says_when_to_come_back(upstream: str) -> None:
    with Gateway(upstream, per_minute=1, burst=2) as gate:
        model = vllm_chat_model(f"{gate.url}/v1", model="m", max_retries=0)
        model.invoke("1")
        model.invoke("2")
        with pytest.raises(RateLimitError):
            model.invoke("3")
        request = urllib.request.Request(f"{gate.url}/v1/chat/completions", b"{}")
        with pytest.raises(urllib.error.HTTPError) as err:
            urllib.request.urlopen(request, timeout=5)
        assert err.value.code == 429 and 1 <= int(err.value.headers["Retry-After"]) <= 60
    assert [c.status for c in gate.calls] == [200, 200, 429, 429]


def test_the_backup_answers_when_the_vendor_refuses(upstream: str) -> None:
    with Gateway(upstream, per_minute=1, burst=1) as gate, Gateway(upstream) as spare:
        first = vllm_chat_model(f"{gate.url}/v1", model="m", max_retries=0)
        model = with_backup(first, vllm_chat_model(f"{spare.url}/v1", model="m"))
        people, broker = make_population(5, seed=1)
        records = run_day(build_graph(model), broker, people, seed=1, limit=4)
    assert all(r.error is None and r.seconds > 0 for r in records)
    assert [c.status for c in gate.calls][:2] == [200, 429] and spare.calls


def test_tool_markup_left_in_the_text_is_flagged(upstream: str) -> None:
    _Model.reply = "<tool_call>\n<function=get_quote>"
    try:
        with Gateway(upstream) as gate:
            vllm_chat_model(f"{gate.url}/v1", model="m").invoke("hi")
    finally:
        _Model.reply = "Hello."
    assert gate.calls[0].markup
