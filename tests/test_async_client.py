from __future__ import annotations

import asyncio

import httpx
import pytest

from onesms import (
    AsyncClient,
    Balance,
    Channel,
    DeliveryStatus,
    OneSmsConnectionError,
    OneSmsValidationError,
    RateLimitError,
    SendResult,
    ServerError,
)
from support import Recorder, json_handler, mock_transport


@pytest.fixture(autouse=True)
def _no_sleep(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    sleeps: list[float] = []

    async def fake_sleep(delay: float) -> None:
        sleeps.append(delay)

    monkeypatch.setattr(asyncio, "sleep", fake_sleep)
    return sleeps


def make_client(handler, **kwargs) -> AsyncClient:
    return AsyncClient("test-key", http_transport=mock_transport(handler), **kwargs)


async def test_balance() -> None:
    handler = json_handler(200, {"balance": 42, "apis": {"otp": True}})
    async with make_client(handler) as client:
        result = await client.balance()

    assert isinstance(result, Balance)
    assert result.balance == 42
    assert result.apis.otp is True


async def test_send_otp_sends_idempotency_key() -> None:
    recorder = Recorder()
    handler = json_handler(
        200,
        {"success": True, "messageId": "m", "cost": 1, "balance": 1},
        recorder=recorder,
    )
    async with make_client(handler) as client:
        await client.send_otp("994501234567", "hi", idempotency_key="k-9")

    assert recorder.last.headers["X-Idempotency-Key"] == "k-9"


async def test_send_notification_bulk() -> None:
    handler = json_handler(
        200,
        {
            "success": True,
            "requestedCount": 2,
            "sentCount": 2,
            "failedCount": 0,
            "taskId": "t-1",
            "cost": 4,
            "balance": 10,
        },
    )
    async with make_client(handler) as client:
        result = await client.send_notification(["994501234567", "994502223344"], "hi")

    assert isinstance(result, SendResult)
    assert result.task_id == "t-1"


async def test_task_status_sends_channel() -> None:
    recorder = Recorder()
    handler = json_handler(
        200,
        {
            "taskId": "t-1",
            "channel": "notification",
            "requestedCount": 1,
            "sentCount": 1,
            "failedCount": 0,
            "messages": [],
        },
        recorder=recorder,
    )
    async with make_client(handler) as client:
        await client.task_status("t-1", channel=Channel.NOTIFICATION)

    assert recorder.last.url.params["channel"] == "notification"


async def test_message_status_finality() -> None:
    handler = json_handler(
        200,
        {"messageId": "m", "statusCode": 2, "statusText": "Delivered", "date": None},
    )
    async with make_client(handler) as client:
        result = await client.message_status("m")

    assert result.status is DeliveryStatus.DELIVERED
    assert result.is_final is True


async def test_error_mapping() -> None:
    handler = json_handler(429, {"error": "ip_blocked", "message": "slow"})
    async with make_client(handler, max_retries=0) as client:
        with pytest.raises(RateLimitError):
            await client.balance()


async def test_validation_error_raised() -> None:
    async with make_client(json_handler(200, {})) as client:
        with pytest.raises(OneSmsValidationError):
            await client.send_otp("", "hi")


async def test_retry_then_success() -> None:
    recorder = Recorder()
    queue = [502, 200]

    def handler(request: httpx.Request) -> httpx.Response:
        recorder.requests.append(request)
        return httpx.Response(queue.pop(0), json={"balance": 5, "apis": {}})

    async with make_client(handler, max_retries=3) as client:
        result = await client.balance()

    assert result.balance == 5
    assert len(recorder.requests) == 2


async def test_server_error_not_retried_for_post() -> None:
    recorder = Recorder()
    handler = json_handler(502, {"error": "send_failed"}, recorder=recorder)
    async with make_client(handler, max_retries=3) as client:
        with pytest.raises(ServerError):
            await client.send_otp("994501234567", "hi")

    assert len(recorder.requests) == 1


async def test_transport_error_raises_connection_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down", request=request)

    async with make_client(handler, max_retries=1) as client:
        with pytest.raises(OneSmsConnectionError):
            await client.balance()
