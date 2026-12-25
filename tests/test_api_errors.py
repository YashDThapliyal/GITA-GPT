import groq
import httpx
import pytest

from gita_gpt.api_errors import classify_error
from gita_gpt.exceptions import LLMError

REQUEST = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")


def status_error(cls, status: int, message: str = "upstream said no"):
    return cls(message, response=httpx.Response(status, request=REQUEST), body=None)


@pytest.mark.parametrize(
    ("error", "error_type", "status_code"),
    [
        (status_error(groq.RateLimitError, 429), "rate_limit", 429),
        (status_error(groq.AuthenticationError, 401), "auth_error", 502),
        (status_error(groq.PermissionDeniedError, 403), "auth_error", 502),
        (status_error(groq.NotFoundError, 404), "model_unavailable", 503),
        (
            status_error(groq.BadRequestError, 400, "model_decommissioned: gone"),
            "model_unavailable",
            503,
        ),
        (status_error(groq.APIStatusError, 413), "token_limit", 413),
        (groq.APITimeoutError(request=REQUEST), "network_error", 504),
        (groq.APIConnectionError(request=REQUEST), "network_error", 504),
        (status_error(groq.BadRequestError, 400), "unknown_error", 500),
        (LLMError("empty"), "unknown_error", 500),
        (RuntimeError("secret internal detail"), "unknown_error", 500),
    ],
)
def test_errors_are_classified(error, error_type, status_code):
    api_error = classify_error(error)

    assert api_error.error_type == error_type
    assert api_error.status_code == status_code
    assert api_error.user_message


def test_error_detail_never_leaks_the_exception_text():
    detail = classify_error(RuntimeError("secret internal detail")).to_detail()

    assert set(detail) == {"error_type", "message", "user_message", "retry_after"}
    assert "secret internal detail" not in str(detail)
