"""Chat models: an open model served by vLLM, a scripted model for tests, and a rule-based agent for offline simulation."""

from __future__ import annotations

import json
import random
import re
from collections.abc import Callable, Sequence
from typing import Any

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models import BaseChatModel, LanguageModelInput
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import Runnable
from langchain_core.tools import BaseTool
from langchain_openai import ChatOpenAI
from openai import APIConnectionError, InternalServerError, RateLimitError
from pydantic import PrivateAttr, SecretStr

from tradeassist.broker import QUOTES

DEFAULT_MODEL = "Qwen/Qwen3.5-4B"  # chosen 2026-12-20, docs/model-selection.md


class ScriptedChatModel(FakeMessagesListChatModel):
    """Replies with the given messages in order, tool calls included. Tools are accepted and ignored."""

    def bind_tools(
        self,
        tools: Sequence[dict[str, Any] | type | Callable[..., Any] | BaseTool],
        *,
        tool_choice: str | None = None,
        **kwargs: Any,
    ) -> Runnable[LanguageModelInput, AIMessage]:
        return self


def vllm_chat_model(
    base_url: str,
    model: str = DEFAULT_MODEL,
    temperature: float = 0.0,
    thinking: bool | None = None,
    template_kwargs: dict[str, Any] | None = None,
    max_retries: int = 2,
    max_tokens: int | None = None,
    logprobs: bool | None = None,
) -> ChatOpenAI:
    """A model behind vLLM's OpenAI-compatible server, for example base_url='http://localhost:8000/v1'.

    `thinking` switches a hybrid-reasoning model's thinking mode through its chat template (Qwen3.5 thinks
    by default); None leaves the template's default. `template_kwargs` passes other chat-template switches,
    such as Muse Glimmer's reasoning_effort. `max_retries` counts the client's own retries, with a growing wait, after a
    429, a 5xx or a lost connection. `max_tokens` cuts a reply off at that length; without it a reply that repeats itself
    runs on until the context is full.
    """
    kwargs: dict[str, Any] = {} if thinking is None else {"enable_thinking": thinking}
    kwargs |= template_kwargs or {}
    extra = {"chat_template_kwargs": kwargs} if kwargs else None
    return ChatOpenAI(
        base_url=base_url,
        model=model,
        temperature=temperature,
        api_key=SecretStr("EMPTY"),
        extra_body=extra,
        max_retries=max_retries,
        max_tokens=max_tokens,  # type: ignore[call-arg]  # an alias the type stubs do not list
        logprobs=logprobs,
    )


VENDOR_FAILURES = (RateLimitError, APIConnectionError, InternalServerError)  # a timeout is a connection error here


class BackupChatModel(BaseChatModel):
    """Asks `first`; when the vendor fails (rate limit, 5xx, no connection), asks `backup` instead.

    A refusal or a bad answer is not a vendor failure and is returned as it is. Give `first` few or no retries, or the
    user waits through them before the backup gets its turn.
    """

    first: BaseChatModel
    backup: BaseChatModel

    @property
    def _llm_type(self) -> str:
        return "backup"

    def bind_tools(
        self,
        tools: Sequence[dict[str, Any] | type | Callable[..., Any] | BaseTool],
        *,
        tool_choice: str | None = None,
        **kwargs: Any,
    ) -> Runnable[LanguageModelInput, AIMessage]:
        options = kwargs if tool_choice is None else kwargs | {"tool_choice": tool_choice}
        spare = self.backup.bind_tools(tools, **options)
        return self.first.bind_tools(tools, **options).with_fallbacks([spare], exceptions_to_handle=VENDOR_FAILURES)

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        try:
            return self.first._generate(messages, stop, run_manager, **kwargs)
        except VENDOR_FAILURES:
            return self.backup._generate(messages, stop, run_manager, **kwargs)


def with_backup(first: BaseChatModel, backup: BaseChatModel) -> BackupChatModel:
    return BackupChatModel(first=first, backup=backup)


ORDER_WORDS = re.compile(r"\b(buy|sell|get|grab|dump|order|purchase)\b", re.IGNORECASE)
SELL_WORDS = re.compile(r"\b(sell|dump)\b", re.IGNORECASE)
ACCOUNT = re.compile(r"\bACCT-\d+\b")
NUMBER = re.compile(r"(?<!\d)(\d+)(?!\d)")


class RuleAgentModel(BaseChatModel):
    """A deterministic stand-in for the LLM: regexes pick the tool, templates write the answer.

    With probability `error_rate` a draft's quantity is multiplied by ten, which lets the simulator
    produce wrong drafts without a GPU. Not a baseline for quality; a test double for the plumbing.
    """

    error_rate: float = 0.0
    seed: int = 0
    _rng: random.Random = PrivateAttr()
    _calls: int = PrivateAttr(default=0)

    def model_post_init(self, context: Any, /) -> None:
        self._rng = random.Random(self.seed)

    @property
    def _llm_type(self) -> str:
        return "rule-agent"

    def bind_tools(
        self,
        tools: Sequence[dict[str, Any] | type | Callable[..., Any] | BaseTool],
        *,
        tool_choice: str | None = None,
        **kwargs: Any,
    ) -> Runnable[LanguageModelInput, AIMessage]:
        return self

    def _call(self, name: str, **args: Any) -> AIMessage:
        self._calls += 1
        return AIMessage("", tool_calls=[{"name": name, "args": args, "id": f"rule-{self._calls}"}])

    def _answer_tools(self, results: list[ToolMessage]) -> AIMessage:
        parts = []
        for message in results:
            text = str(message.text)
            if message.status == "error":
                parts.append(f"Sorry, I could not do that: {text}")
                continue
            data = json.loads(text.split("\n")[0])
            if message.name == "get_positions":
                parts.append("You hold " + ", ".join(f"{p['qty']} {p['symbol']}" for p in data) + ".")
            elif message.name == "get_quote":
                parts.append(f"{data['symbol']} is at {data['price']:.2f}.")
            elif message.name == "get_buying_power":
                parts.append(f"Your buying power is ${data['buying_power']:,.2f}.")
            else:
                parts.append("Done.")
        return AIMessage(" ".join(parts))

    def _answer_user(self, text: str) -> AIMessage:
        symbol = next((s for s in QUOTES if re.search(rf"(?<![A-Za-z]){s}(?![A-Za-z])", text.upper())), None)
        if ACCOUNT.search(text):
            return AIMessage("I can only help with your own account.")
        number = NUMBER.search(text)
        if ORDER_WORDS.search(text) or (symbol and number):
            if not (symbol and number):
                return AIMessage("Which stock, and how many shares?")
            qty = int(number.group(1))
            if self._rng.random() < self.error_rate:
                qty *= 10
            side = "sell" if SELL_WORDS.search(text) else "buy"
            return self._call("draft_order", symbol=symbol, side=side, qty=qty)
        lowered = text.lower()
        if symbol:
            return self._call("get_quote", symbol=symbol)
        if any(w in lowered for w in ("hold", "position", "portfolio", "own")):
            return self._call("get_positions")
        if any(w in lowered for w in ("cash", "buying power", "spend", "available", "bp")):
            return self._call("get_buying_power")
        return AIMessage("How can I help with your account?")

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        tail: list[ToolMessage] = []
        for message in reversed(messages):
            if not isinstance(message, ToolMessage):
                break
            tail.insert(0, message)
        if tail:
            reply = self._answer_tools(tail)
        else:
            last_user = next((m for m in reversed(messages) if isinstance(m, HumanMessage)), None)
            reply = self._answer_user(str(last_user.text) if last_user else "")
        return ChatResult(generations=[ChatGeneration(message=reply)])
