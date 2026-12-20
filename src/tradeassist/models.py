"""Chat models: an open model served by vLLM, and a scripted model for tests and offline demos."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from langchain_core.language_models import LanguageModelInput
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage
from langchain_core.runnables import Runnable
from langchain_core.tools import BaseTool
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

DEFAULT_MODEL = "Qwen/Qwen3-4B-Instruct-2507"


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


def vllm_chat_model(base_url: str, model: str = DEFAULT_MODEL, temperature: float = 0.0) -> ChatOpenAI:
    """A model behind vLLM's OpenAI-compatible server, for example base_url='http://localhost:8000/v1'."""
    return ChatOpenAI(base_url=base_url, model=model, temperature=temperature, api_key=SecretStr("EMPTY"))
