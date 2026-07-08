from __future__ import annotations

import pytest

from onesms import (
    AuthenticationError,
    BadRequestError,
    Client,
    ConflictError,
    InsufficientBalanceError,
    NotFoundError,
    OneSmsAPIError,
    PermissionDeniedError,
    RateLimitError,
    ServerError,
)
from support import json_handler, mock_transport


def make_client(handler, **kwargs) -> Client:
    return Client("test-key", http_transport=mock_transport(handler), max_retries=0, **kwargs)


@pytest.mark.parametrize(
    ("status_code", "error_code", "exception"),
    [
        (400, "missing_text", BadRequestError),
        (401, "invalid_api_key", AuthenticationError),
        (403, "no_api_permission", PermissionDeniedError),
        (404, "not_found", NotFoundError),
        (409, "duplicate_in_progress", ConflictError),
    ],
)
def test_status_maps_to_exception(status_code, error_code, exception) -> None:
    handler = json_handler(status_code, {"error": error_code, "message": "boom"})
    with make_client(handler) as client, pytest.raises(exception) as info:
        client.balance()

    err = info.value
    assert isinstance(err, OneSmsAPIError)
    assert err.status_code == status_code
    assert err.error_code == error_code
    assert err.message == "boom"


def test_insufficient_balance_exposes_amounts() -> None:
    handler = json_handler(
        402,
        {"error": "insufficient_balance", "message": "no funds", "required": 50, "balance": 12},
    )
    with make_client(handler) as client, pytest.raises(InsufficientBalanceError) as info:
        client.send_otp("994501234567", "hi")

    assert info.value.required == 50
    assert info.value.balance == 12


def test_rate_limit_carries_retry_after() -> None:
    handler = json_handler(
        429,
        {"error": "ip_blocked", "message": "slow down"},
        headers={"Retry-After": "7"},
    )
    with make_client(handler) as client, pytest.raises(RateLimitError) as info:
        client.balance()

    assert info.value.retry_after == 7.0


def test_server_error_exposes_vendor_fields() -> None:
    handler = json_handler(
        502,
        {
            "error": "send_failed",
            "message": "vendor down",
            "msmErrno": 17,
            "msmErrText": "queue full",
            "hint": "retry later",
        },
    )
    with make_client(handler) as client, pytest.raises(ServerError) as info:
        client.balance()

    assert info.value.msm_errno == 17
    assert info.value.msm_err_text == "queue full"
    assert info.value.hint == "retry later"


def test_missing_message_falls_back_to_status_text() -> None:
    handler = json_handler(418, {})
    with make_client(handler) as client, pytest.raises(OneSmsAPIError) as info:
        client.balance()

    assert info.value.status_code == 418
    assert "418" in info.value.message
    assert info.value.error_code is None


def test_error_str_is_readable() -> None:
    handler = json_handler(400, {"error": "missing_to", "message": "to required"})
    with make_client(handler) as client, pytest.raises(OneSmsAPIError) as info:
        client.balance()

    assert str(info.value) == "[400 missing_to] to required"
