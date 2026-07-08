from __future__ import annotations

import time

import httpx
import pytest

from onesms import Client, OneSmsConnectionError, ServerError
from support import Recorder, mock_transport


@pytest.fixture(autouse=True)
def sleep_calls(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    sleeps: list[float] = []
    monkeypatch.setattr(time, "sleep", sleeps.append)
    return sleeps


def counting_handler(statuses: list[int], *, recorder: Recorder):
    queue = list(statuses)

    def handler(request: httpx.Request) -> httpx.Response:
        recorder.requests.append(request)
        code = queue.pop(0)
        return httpx.Response(code, json={"balance": 5, "apis": {}})

    return handler


def raising_handler(failures: int, *, recorder: Recorder):
    state = {"left": failures}

    def handler(request: httpx.Request) -> httpx.Response:
        recorder.requests.append(request)
        if state["left"] > 0:
            state["left"] -= 1
            raise httpx.ConnectError("boom", request=request)
        return httpx.Response(200, json={"balance": 5, "apis": {}})

    return handler


def make_client(handler, **kwargs) -> Client:
    return Client("test-key", http_transport=mock_transport(handler), **kwargs)


def test_get_retries_on_server_error_then_succeeds() -> None:
    recorder = Recorder()
    handler = counting_handler([502, 502, 200], recorder=recorder)
    with make_client(handler, max_retries=3) as client:
        result = client.balance()

    assert result.balance == 5
    assert len(recorder.requests) == 3


def test_get_gives_up_after_max_retries() -> None:
    recorder = Recorder()
    handler = counting_handler([502, 502, 502, 502], recorder=recorder)
    with make_client(handler, max_retries=2) as client, pytest.raises(ServerError):
        client.balance()

    assert len(recorder.requests) == 3


def test_post_without_idempotency_key_does_not_retry_server_error() -> None:
    recorder = Recorder()
    handler = counting_handler([502], recorder=recorder)
    with make_client(handler, max_retries=3) as client, pytest.raises(ServerError):
        client.send_otp("994501234567", "hi")

    assert len(recorder.requests) == 1


def test_post_with_idempotency_key_retries_server_error() -> None:
    recorder = Recorder()
    handler = counting_handler([502, 200], recorder=recorder)
    with make_client(handler, max_retries=3) as client:
        client.send_otp("994501234567", "hi", idempotency_key="k-1")

    assert len(recorder.requests) == 2


def test_rate_limit_retries_even_without_idempotency_key() -> None:
    recorder = Recorder()
    handler = counting_handler([429, 200], recorder=recorder)
    with make_client(handler, max_retries=3) as client:
        client.send_otp("994501234567", "hi")

    assert len(recorder.requests) == 2


def test_rate_limit_retry_honors_retry_after(sleep_calls: list[float]) -> None:
    recorder = Recorder()

    def handler(request: httpx.Request) -> httpx.Response:
        recorder.requests.append(request)
        if len(recorder.requests) == 1:
            return httpx.Response(429, json={"error": "ip_blocked"}, headers={"Retry-After": "9"})
        return httpx.Response(200, json={"balance": 5, "apis": {}})

    with make_client(handler, max_retries=3) as client:
        client.balance()

    assert sleep_calls == [9.0]


def test_transport_error_retried_for_get() -> None:
    recorder = Recorder()
    handler = raising_handler(2, recorder=recorder)
    with make_client(handler, max_retries=3) as client:
        result = client.balance()

    assert result.balance == 5
    assert len(recorder.requests) == 3


def test_transport_error_not_retried_for_non_idempotent_post() -> None:
    recorder = Recorder()
    handler = raising_handler(5, recorder=recorder)
    with make_client(handler, max_retries=3) as client, pytest.raises(OneSmsConnectionError):
        client.send_otp("994501234567", "hi")

    assert len(recorder.requests) == 1


def test_transport_error_exhausted_raises_connection_error() -> None:
    recorder = Recorder()
    handler = raising_handler(5, recorder=recorder)
    with make_client(handler, max_retries=2) as client, pytest.raises(OneSmsConnectionError):
        client.balance()

    assert len(recorder.requests) == 3
