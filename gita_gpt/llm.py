"""The language-model boundary: a small protocol and its Groq implementation."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Protocol

from groq import Groq

from gita_gpt.config import Settings
from gita_gpt.exceptions import LLMError
from gita_gpt.prompts import Message

REQUEST_TIMEOUT_SECONDS = 30.0
# One retry keeps a slow or rate-limited Groq call from holding a request for minutes.
MAX_RETRIES = 1


class ChatModel(Protocol):
    """Anything that can turn chat messages into a reply."""

    def complete(
        self, messages: Sequence[Message], *, temperature: float, max_tokens: int
    ) -> str: ...


class GroqChatModel:
    """ChatModel backed by Groq's chat completions API."""

    def __init__(self, client: Any, model: str) -> None:
        self._client = client
        self._model = model

    def complete(self, messages: Sequence[Message], *, temperature: float, max_tokens: int) -> str:
        completion = self._client.chat.completions.create(
            messages=list(messages),
            model=self._model,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        content = completion.choices[0].message.content if completion.choices else None
        if not content or not content.strip():
            raise LLMError("The model returned an empty response")
        return content.strip()


def create_chat_model(settings: Settings) -> GroqChatModel | None:
    """Return a Groq-backed model, or None when no API key is configured."""
    if settings.groq_api_key is None:
        return None
    client = Groq(
        api_key=settings.groq_api_key,
        timeout=REQUEST_TIMEOUT_SECONDS,
        max_retries=MAX_RETRIES,
    )
    return GroqChatModel(client, settings.groq_model)
