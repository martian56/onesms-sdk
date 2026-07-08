from __future__ import annotations

import httpx
import pytest

from onesms import Client, OneSmsValidationError
from onesms._transport import MAX_RECIPIENTS, MAX_TEXT_LENGTH


def unreachable_handler(request: httpx.Request) -> httpx.Response:  # pragma: no cover
    raise AssertionError("request should not be sent when validation fails")


def make_client() -> Client:
    return Client("test-key", http_transport=httpx.MockTransport(unreachable_handler))


def test_empty_recipient_rejected() -> None:
    with make_client() as client, pytest.raises(OneSmsValidationError):
        client.send_otp("", "hi")


def test_empty_text_rejected() -> None:
    with make_client() as client, pytest.raises(OneSmsValidationError):
        client.send_otp("994501234567", "")


def test_text_too_long_rejected() -> None:
    with make_client() as client, pytest.raises(OneSmsValidationError):
        client.send_notification(["994501234567"], "x" * (MAX_TEXT_LENGTH + 1))


def test_empty_recipient_list_rejected() -> None:
    with make_client() as client, pytest.raises(OneSmsValidationError):
        client.send_notification([], "hi")


def test_too_many_recipients_rejected() -> None:
    with make_client() as client, pytest.raises(OneSmsValidationError):
        client.send_notification(["994501234567"] * (MAX_RECIPIENTS + 1), "hi")


def test_idempotency_key_too_long_rejected() -> None:
    with make_client() as client, pytest.raises(OneSmsValidationError):
        client.send_otp("994501234567", "hi", idempotency_key="k" * 129)
