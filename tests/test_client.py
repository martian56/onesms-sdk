from __future__ import annotations

import httpx
import pytest

from onesms import (
    Balance,
    Channel,
    Client,
    DeliveryStatus,
    MessageStatus,
    OtpResult,
    SendResult,
    TaskStatus,
)
from support import Recorder, json_handler, mock_transport


def make_client(handler, **kwargs) -> Client:
    return Client("test-key", http_transport=mock_transport(handler), **kwargs)


def test_balance_parses_permissions() -> None:
    recorder = Recorder()
    handler = json_handler(
        200,
        {"balance": 1250, "apis": {"otp": True, "bulk": False, "advertising": True}},
        recorder=recorder,
    )
    with make_client(handler) as client:
        result = client.balance()

    assert isinstance(result, Balance)
    assert result.balance == 1250
    assert result.apis.otp is True
    assert result.apis.bulk is False
    assert result.apis.advertising is True
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == "/api/v1/balance"
    assert recorder.last.headers["X-API-Key"] == "test-key"


def test_send_otp_shapes_request_and_parses_result() -> None:
    recorder = Recorder()
    handler = json_handler(
        200,
        {"success": True, "messageId": "m-1", "cost": 3, "balance": 900},
        recorder=recorder,
    )
    with make_client(handler, sender_name="ACME") as client:
        result = client.send_otp("994501234567", "Code 123456")

    assert isinstance(result, OtpResult)
    assert result.success is True
    assert result.message_id == "m-1"
    assert result.cost == 3
    assert result.balance == 900
    assert recorder.last.url.path == "/api/v1/sms/otp"
    assert recorder.body() == {
        "to": "994501234567",
        "text": "Code 123456",
        "senderName": "ACME",
    }
    assert "X-Idempotency-Key" not in recorder.last.headers


def test_send_otp_sends_idempotency_key() -> None:
    recorder = Recorder()
    handler = json_handler(
        200,
        {"success": True, "messageId": "m-2", "cost": 3, "balance": 897},
        recorder=recorder,
    )
    with make_client(handler) as client:
        client.send_otp("994501234567", "hi", idempotency_key="key-42")

    assert recorder.last.headers["X-Idempotency-Key"] == "key-42"


def test_send_otp_per_call_sender_overrides_default() -> None:
    recorder = Recorder()
    handler = json_handler(
        200,
        {"success": True, "messageId": "m", "cost": 1, "balance": 1},
        recorder=recorder,
    )
    with make_client(handler, sender_name="DEFAULT") as client:
        client.send_otp("994501234567", "hi", sender_name="OTHER")

    assert recorder.body()["senderName"] == "OTHER"


def test_send_notification_single_recipient() -> None:
    recorder = Recorder()
    handler = json_handler(
        200,
        {
            "success": True,
            "requestedCount": 1,
            "sentCount": 1,
            "failedCount": 0,
            "messageIds": ["m-10"],
            "cost": 4,
            "balance": 500,
            "rejected": [],
        },
        recorder=recorder,
    )
    with make_client(handler) as client:
        result = client.send_notification(["994501234567"], "Salam")

    assert isinstance(result, SendResult)
    assert result.requested_count == 1
    assert result.sent_count == 1
    assert result.message_ids == ("m-10",)
    assert result.task_id is None
    assert result.rejected == ()
    assert recorder.last.url.path == "/api/v1/sms/notification"
    assert recorder.body()["recipients"] == ["994501234567"]


def test_send_notification_bulk_parses_task_and_rejected() -> None:
    handler = json_handler(
        200,
        {
            "success": True,
            "requestedCount": 3,
            "sentCount": 2,
            "failedCount": 1,
            "taskId": "t-77",
            "cost": 8,
            "refunded": 4,
            "balance": 480,
            "rejected": [{"number": "000", "reason": "invalid_phone_format"}],
        },
    )
    with make_client(handler) as client:
        result = client.send_notification(["994501234567", "994502223344", "000"], "Salam")

    assert result.task_id == "t-77"
    assert result.refunded == 4
    assert result.failed_count == 1
    assert len(result.rejected) == 1
    assert result.rejected[0].number == "000"
    assert result.rejected[0].reason == "invalid_phone_format"


def test_send_advertising_hits_advertising_path() -> None:
    recorder = Recorder()
    handler = json_handler(
        200,
        {
            "success": True,
            "requestedCount": 1,
            "sentCount": 1,
            "failedCount": 0,
            "messageIds": ["m-a"],
            "cost": 2,
            "balance": 100,
        },
        recorder=recorder,
    )
    with make_client(handler) as client:
        client.send_advertising(["994501234567"], "Endirim")

    assert recorder.last.url.path == "/api/v1/sms/advertising"


def test_message_status_exposes_enum_and_finality() -> None:
    handler = json_handler(
        200,
        {
            "messageId": "m-1",
            "statusCode": 2,
            "statusText": "Delivered",
            "date": "2026-07-08T10:00:00Z",
        },
    )
    with make_client(handler) as client:
        result = client.message_status("m-1")

    assert isinstance(result, MessageStatus)
    assert result.status is DeliveryStatus.DELIVERED
    assert result.is_final is True
    assert result.date is not None
    assert result.date.year == 2026


def test_message_status_pending_is_not_final() -> None:
    handler = json_handler(
        200,
        {"messageId": "m-1", "statusCode": 0, "statusText": "Pending", "date": None},
    )
    with make_client(handler) as client:
        result = client.message_status("m-1")

    assert result.status is DeliveryStatus.PENDING
    assert result.is_final is False
    assert result.date is None


def test_task_status_parses_messages_and_sends_channel() -> None:
    recorder = Recorder()
    handler = json_handler(
        200,
        {
            "taskId": "t-1",
            "channel": "advertising",
            "requestedCount": 2,
            "sentCount": 2,
            "failedCount": 0,
            "messages": [
                {
                    "messageId": "m-1",
                    "phone": "994501234567",
                    "statusCode": 2,
                    "statusText": "Delivered",
                    "date": "2026-07-08T10:00:00Z",
                },
                {
                    "messageId": "m-2",
                    "phone": "994502223344",
                    "statusCode": 1,
                    "statusText": "Sent",
                    "date": None,
                },
            ],
        },
        recorder=recorder,
    )
    with make_client(handler) as client:
        result = client.task_status("t-1", channel=Channel.ADVERTISING)

    assert isinstance(result, TaskStatus)
    assert result.channel == "advertising"
    assert len(result.messages) == 2
    assert result.messages[0].is_final is True
    assert result.messages[1].is_final is False
    assert recorder.last.url.params["channel"] == "advertising"


def test_empty_api_key_raises() -> None:
    with pytest.raises(ValueError, match="api_key"):
        Client("")


def test_non_dict_body_yields_empty_payload() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=[1, 2, 3])

    with make_client(handler) as client:
        result = client.balance()

    assert result.balance == 0
