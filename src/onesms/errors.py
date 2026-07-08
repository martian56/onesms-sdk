from __future__ import annotations

from typing import Any


class OneSmsError(Exception):
    pass


class OneSmsValidationError(OneSmsError):
    pass


class OneSmsConnectionError(OneSmsError):
    pass


class OneSmsAPIError(OneSmsError):
    def __init__(
        self,
        message: str,
        *,
        status_code: int,
        error_code: str | None = None,
        payload: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        self.payload: dict[str, Any] = payload or {}

    def __str__(self) -> str:
        return f"[{self.status_code} {self.error_code or 'error'}] {self.message}"


class BadRequestError(OneSmsAPIError):
    pass


class AuthenticationError(OneSmsAPIError):
    pass


class PermissionDeniedError(OneSmsAPIError):
    pass


class NotFoundError(OneSmsAPIError):
    pass


class ConflictError(OneSmsAPIError):
    pass


class InsufficientBalanceError(OneSmsAPIError):
    def __init__(
        self,
        message: str,
        *,
        status_code: int,
        error_code: str | None = None,
        payload: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message, status_code=status_code, error_code=error_code, payload=payload
        )
        self.required = _as_int(self.payload.get("required"))
        self.balance = _as_int(self.payload.get("balance"))


class RateLimitError(OneSmsAPIError):
    def __init__(
        self,
        message: str,
        *,
        status_code: int,
        error_code: str | None = None,
        payload: dict[str, Any] | None = None,
        retry_after: float | None = None,
    ) -> None:
        super().__init__(
            message, status_code=status_code, error_code=error_code, payload=payload
        )
        self.retry_after = retry_after


class ServerError(OneSmsAPIError):
    def __init__(
        self,
        message: str,
        *,
        status_code: int,
        error_code: str | None = None,
        payload: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message, status_code=status_code, error_code=error_code, payload=payload
        )
        self.msm_errno = _as_int(self.payload.get("msmErrno"))
        self.msm_err_text = _as_str(self.payload.get("msmErrText"))
        self.hint = _as_str(self.payload.get("hint"))


def _as_int(value: object) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return None
    return None


def _as_str(value: object) -> str | None:
    return value if isinstance(value, str) else None
