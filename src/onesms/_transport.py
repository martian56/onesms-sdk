from __future__ import annotations

import random
from typing import TYPE_CHECKING, Any

from onesms.errors import (
    AuthenticationError,
    BadRequestError,
    ConflictError,
    InsufficientBalanceError,
    NotFoundError,
    OneSmsAPIError,
    OneSmsValidationError,
    PermissionDeniedError,
    RateLimitError,
    ServerError,
)

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

DEFAULT_BASE_URL = "https://1sms.az/api/v1"
DEFAULT_SENDER = "1sms.az"
DEFAULT_TIMEOUT = 30.0
DEFAULT_MAX_RETRIES = 3

MAX_TEXT_LENGTH = 1530
MAX_RECIPIENTS = 10_000
MAX_IDEMPOTENCY_KEY_LENGTH = 128

_BACKOFF_BASE = 0.5
_BACKOFF_CAP = 30.0
_RETRYABLE_SERVER_STATUS = frozenset({502, 503, 504})

_STATUS_EXCEPTIONS: dict[int, type[OneSmsAPIError]] = {
    400: BadRequestError,
    401: AuthenticationError,
    402: InsufficientBalanceError,
    403: PermissionDeniedError,
    404: NotFoundError,
    409: ConflictError,
}


def validate_to(to: str) -> None:
    if not to:
        raise OneSmsValidationError("to must not be empty")


def validate_text(text: str) -> None:
    if not text:
        raise OneSmsValidationError("text must not be empty")
    if len(text) > MAX_TEXT_LENGTH:
        raise OneSmsValidationError(f"text must not exceed {MAX_TEXT_LENGTH} characters")


def validate_recipients(recipients: Sequence[str]) -> list[str]:
    result = list(recipients)
    if not result:
        raise OneSmsValidationError("recipients must not be empty")
    if len(result) > MAX_RECIPIENTS:
        raise OneSmsValidationError(f"recipients must not exceed {MAX_RECIPIENTS} numbers")
    return result


def validate_idempotency_key(key: str | None) -> None:
    if key is not None and len(key) > MAX_IDEMPOTENCY_KEY_LENGTH:
        raise OneSmsValidationError(
            f"idempotency key must not exceed {MAX_IDEMPOTENCY_KEY_LENGTH} characters"
        )


def idempotency_headers(key: str | None) -> dict[str, str]:
    return {"X-Idempotency-Key": key} if key else {}


def error_from_response(
    status_code: int,
    payload: Any,
    retry_after: float | None = None,
) -> OneSmsAPIError:
    body = payload if isinstance(payload, dict) else None
    error_code = body.get("error") if body else None
    message = body.get("message") if body else None
    if not isinstance(message, str) or not message:
        message = f"request failed with status {status_code}"
    error_code = error_code if isinstance(error_code, str) else None

    if status_code == 429:
        return RateLimitError(
            message,
            status_code=status_code,
            error_code=error_code,
            payload=body,
            retry_after=retry_after,
        )
    exception_class = _STATUS_EXCEPTIONS.get(status_code)
    if exception_class is not None:
        return exception_class(
            message, status_code=status_code, error_code=error_code, payload=body
        )
    if status_code >= 500:
        return ServerError(message, status_code=status_code, error_code=error_code, payload=body)
    return OneSmsAPIError(message, status_code=status_code, error_code=error_code, payload=body)


def should_retry(
    *,
    attempt: int,
    max_retries: int,
    status_code: int | None,
    is_transport_error: bool,
    idempotent: bool,
) -> bool:
    if attempt >= max_retries:
        return False
    if is_transport_error:
        return idempotent
    if status_code == 429:
        return True
    if status_code in _RETRYABLE_SERVER_STATUS:
        return idempotent
    return False


def retry_delay(*, attempt: int, retry_after: float | None) -> float:
    if retry_after is not None and retry_after >= 0:
        return retry_after
    delay = min(_BACKOFF_CAP, _BACKOFF_BASE * 2.0**attempt)
    return delay + random.uniform(0, _BACKOFF_BASE)


def parse_retry_after(headers: Mapping[str, str]) -> float | None:
    value = headers.get("Retry-After")
    if value is None:
        return None
    try:
        return float(value)
    except ValueError:
        return None
