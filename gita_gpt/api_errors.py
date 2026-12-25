"""Mapping failures to safe, user-friendly API errors."""

from __future__ import annotations

from dataclasses import dataclass

import groq


@dataclass(frozen=True, slots=True)
class ApiError:
    """An error as shown to API clients. Never contains internal details."""

    status_code: int
    error_type: str
    message: str
    user_message: str
    retry_after: int = 0

    def to_detail(self) -> dict[str, str | int]:
        return {
            "error_type": self.error_type,
            "message": self.message,
            "user_message": self.user_message,
            "retry_after": self.retry_after,
        }


INVALID_REQUEST = ApiError(
    status_code=422,
    error_type="invalid_request",
    message="The request was invalid.",
    user_message="📝 Please ask a question of up to 500 characters and choose 1-10 verses.",
)
NOT_CONFIGURED = ApiError(
    status_code=503,
    error_type="not_configured",
    message="GROQ_API_KEY is not set on the server.",
    user_message="🔐 This server has no AI key configured yet. Set GROQ_API_KEY and restart.",
)
DATABASE_UNAVAILABLE = ApiError(
    status_code=503,
    error_type="database_unavailable",
    message="The verse index is not available.",
    user_message="🕉️ The verse library is unavailable right now. Please try again shortly.",
)
RATE_LIMIT = ApiError(
    status_code=429,
    error_type="rate_limit",
    message="The AI service is rate limited. Please wait and try again.",
    user_message="🌊 The divine wisdom is in high demand right now. Please wait a moment.",
    retry_after=60,
)
MODEL_UNAVAILABLE = ApiError(
    status_code=503,
    error_type="model_unavailable",
    message="The AI model is unavailable.",
    user_message="🕉️ The divine connection is temporarily unavailable. Please try again later.",
    retry_after=300,
)
TOKEN_LIMIT = ApiError(
    status_code=413,
    error_type="token_limit",
    message="The request was too large for the AI service.",
    user_message="📝 Your question is too detailed. Please try a shorter, more focused one.",
)
AUTH_ERROR = ApiError(
    status_code=502,
    error_type="auth_error",
    message="The AI service rejected the server's credentials.",
    user_message="🔐 There's an issue with the divine connection. Please contact the site owner.",
)
NETWORK_ERROR = ApiError(
    status_code=504,
    error_type="network_error",
    message="The AI service could not be reached.",
    user_message="🌐 The divine connection is weak. Please try again in a moment.",
    retry_after=30,
)
UNKNOWN_ERROR = ApiError(
    status_code=500,
    error_type="unknown_error",
    message="An unexpected error occurred.",
    user_message="✨ The divine wisdom is temporarily unavailable. Please try again later.",
    retry_after=60,
)

PAYLOAD_TOO_LARGE = 413
_DECOMMISSIONED = "decommissioned"


def classify_error(error: Exception) -> ApiError:
    """Pick the API error that best describes the failure."""
    if isinstance(error, groq.RateLimitError):
        return RATE_LIMIT
    if isinstance(error, (groq.AuthenticationError, groq.PermissionDeniedError)):
        return AUTH_ERROR
    if isinstance(error, groq.NotFoundError):
        return MODEL_UNAVAILABLE
    if isinstance(error, groq.APIConnectionError):
        return NETWORK_ERROR
    if isinstance(error, groq.APIStatusError):
        if error.status_code == PAYLOAD_TOO_LARGE:
            return TOKEN_LIMIT
        if _DECOMMISSIONED in str(error).lower():
            return MODEL_UNAVAILABLE
    return UNKNOWN_ERROR
