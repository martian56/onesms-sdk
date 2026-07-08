from __future__ import annotations

import time

from onesms import (
    DeliveryStatus,
    WebhookEvent,
    compute_signature,
    verify_signature,
)

SECRET = "whsec_test"


def fresh_timestamp() -> str:
    return str(int(time.time()))


def test_valid_signature_passes() -> None:
    body = b'{"event":"sms.status_changed"}'
    ts = fresh_timestamp()
    sig = compute_signature(SECRET, ts, body)

    assert verify_signature(SECRET, ts, body, sig) is True


def test_tampered_body_fails() -> None:
    ts = fresh_timestamp()
    sig = compute_signature(SECRET, ts, b'{"event":"a"}')

    assert verify_signature(SECRET, ts, b'{"event":"b"}', sig) is False


def test_wrong_secret_fails() -> None:
    body = b"payload"
    ts = fresh_timestamp()
    sig = compute_signature("other", ts, body)

    assert verify_signature(SECRET, ts, body, sig) is False


def test_stale_timestamp_rejected() -> None:
    body = b"payload"
    ts = str(int(time.time()) - 3600)
    sig = compute_signature(SECRET, ts, body)

    assert verify_signature(SECRET, ts, body, sig) is False


def test_non_numeric_timestamp_rejected() -> None:
    body = b"payload"
    sig = compute_signature(SECRET, "not-a-number", body)

    assert verify_signature(SECRET, "not-a-number", body, sig) is False


def test_tolerance_window_can_be_widened() -> None:
    body = b"payload"
    ts = str(int(time.time()) - 3600)
    sig = compute_signature(SECRET, ts, body)

    assert verify_signature(SECRET, ts, body, sig, tolerance_seconds=7200) is True


def test_webhook_event_parses_payload() -> None:
    event = WebhookEvent.from_payload(
        {
            "event": "sms.status_changed",
            "messageId": "m-1",
            "statusCode": 2,
            "statusText": "Delivered",
            "phone": "994501234567",
            "timestamp": "2026-07-08T10:00:00Z",
        }
    )

    assert event.event == "sms.status_changed"
    assert event.message_id == "m-1"
    assert event.status is DeliveryStatus.DELIVERED
    assert event.is_final is True
    assert event.phone == "994501234567"
    assert event.timestamp is not None


def test_webhook_event_pending_not_final() -> None:
    event = WebhookEvent.from_payload({"statusCode": 0})

    assert event.status is DeliveryStatus.PENDING
    assert event.is_final is False
