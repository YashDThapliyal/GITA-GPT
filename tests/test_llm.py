from types import SimpleNamespace

import pytest

from gita_gpt.config import load_settings
from gita_gpt.exceptions import LLMError
from gita_gpt.llm import MAX_RETRIES, REQUEST_TIMEOUT_SECONDS, GroqChatModel, create_chat_model

MESSAGES = [{"role": "user", "content": "hi"}]


class StubClient:
    def __init__(self, completion) -> None:
        self.requests: list[dict] = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))
        self._completion = completion

    def _create(self, **kwargs):
        self.requests.append(kwargs)
        return self._completion


def completion_with(content):
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])


def test_complete_returns_the_trimmed_reply():
    client = StubClient(completion_with("  an answer \n"))
    model = GroqChatModel(client, "some-model")

    assert model.complete(MESSAGES, temperature=0.5, max_tokens=10) == "an answer"
    assert client.requests == [
        {"messages": MESSAGES, "model": "some-model", "temperature": 0.5, "max_tokens": 10}
    ]


@pytest.mark.parametrize(
    "completion", [completion_with(None), completion_with("  "), SimpleNamespace(choices=[])]
)
def test_complete_rejects_an_empty_reply(completion):
    model = GroqChatModel(StubClient(completion), "some-model")

    with pytest.raises(LLMError, match="empty"):
        model.complete(MESSAGES, temperature=0.5, max_tokens=10)


def test_no_chat_model_without_an_api_key():
    assert create_chat_model(load_settings({})) is None


def test_chat_model_is_created_with_an_api_key():
    model = create_chat_model(load_settings({"GROQ_API_KEY": "test-key"}))

    assert isinstance(model, GroqChatModel)
    assert model._client.max_retries == MAX_RETRIES
    assert model._client.timeout == REQUEST_TIMEOUT_SECONDS
