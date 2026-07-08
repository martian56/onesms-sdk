from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, Any

import httpx

from onesms import _transport as transport
from onesms.enums import Channel
from onesms.errors import OneSmsConnectionError
from onesms.models import Balance, MessageStatus, OtpResult, SendResult, TaskStatus

if TYPE_CHECKING:
    from collections.abc import Sequence
    from types import TracebackType


class AsyncClient:
    def __init__(
        self,
        api_key: str,
        *,
        sender_name: str = transport.DEFAULT_SENDER,
        base_url: str = transport.DEFAULT_BASE_URL,
        timeout: float = transport.DEFAULT_TIMEOUT,
        max_retries: int = transport.DEFAULT_MAX_RETRIES,
        http_transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        if not api_key:
            raise ValueError("api_key must not be empty")
        self._sender_name = sender_name
        self._max_retries = max_retries
        self._http = httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            headers={"X-API-Key": api_key},
            timeout=timeout,
            transport=http_transport,
        )

    async def __aenter__(self) -> AsyncClient:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self.close()

    async def close(self) -> None:
        await self._http.aclose()

    async def balance(self) -> Balance:
        return Balance.from_payload(await self._request("GET", "/balance", idempotent=True))

    async def send_otp(
        self,
        to: str,
        text: str,
        *,
        sender_name: str | None = None,
        idempotency_key: str | None = None,
    ) -> OtpResult:
        transport.validate_to(to)
        transport.validate_text(text)
        transport.validate_idempotency_key(idempotency_key)
        body = {"to": to, "text": text, "senderName": sender_name or self._sender_name}
        payload = await self._request(
            "POST",
            "/sms/otp",
            json=body,
            headers=transport.idempotency_headers(idempotency_key),
            idempotent=idempotency_key is not None,
        )
        return OtpResult.from_payload(payload)

    async def send_notification(
        self,
        recipients: Sequence[str],
        text: str,
        *,
        sender_name: str | None = None,
        idempotency_key: str | None = None,
    ) -> SendResult:
        return await self._send("/sms/notification", recipients, text, sender_name, idempotency_key)

    async def send_advertising(
        self,
        recipients: Sequence[str],
        text: str,
        *,
        sender_name: str | None = None,
        idempotency_key: str | None = None,
    ) -> SendResult:
        return await self._send("/sms/advertising", recipients, text, sender_name, idempotency_key)

    async def message_status(self, message_id: str) -> MessageStatus:
        payload = await self._request("GET", f"/sms/status/{message_id}", idempotent=True)
        return MessageStatus.from_payload(payload)

    async def task_status(
        self, task_id: str, *, channel: Channel = Channel.NOTIFICATION
    ) -> TaskStatus:
        payload = await self._request(
            "GET",
            f"/sms/task-status/{task_id}",
            params={"channel": Channel(channel).value},
            idempotent=True,
        )
        return TaskStatus.from_payload(payload)

    async def _send(
        self,
        path: str,
        recipients: Sequence[str],
        text: str,
        sender_name: str | None,
        idempotency_key: str | None,
    ) -> SendResult:
        numbers = transport.validate_recipients(recipients)
        transport.validate_text(text)
        transport.validate_idempotency_key(idempotency_key)
        body = {"recipients": numbers, "text": text, "senderName": sender_name or self._sender_name}
        payload = await self._request(
            "POST",
            path,
            json=body,
            headers=transport.idempotency_headers(idempotency_key),
            idempotent=idempotency_key is not None,
        )
        return SendResult.from_payload(payload)

    async def _request(
        self,
        method: str,
        path: str,
        *,
        json: dict[str, Any] | None = None,
        params: dict[str, str] | None = None,
        headers: dict[str, str] | None = None,
        idempotent: bool,
    ) -> dict[str, Any]:
        attempt = 0
        while True:
            try:
                response = await self._http.request(
                    method, path, json=json, params=params, headers=headers
                )
            except httpx.TransportError as exc:
                if transport.should_retry(
                    attempt=attempt,
                    max_retries=self._max_retries,
                    status_code=None,
                    is_transport_error=True,
                    idempotent=idempotent,
                ):
                    await asyncio.sleep(transport.retry_delay(attempt=attempt, retry_after=None))
                    attempt += 1
                    continue
                raise OneSmsConnectionError(str(exc)) from exc

            if response.status_code >= 400:
                retry_after = transport.parse_retry_after(response.headers)
                if transport.should_retry(
                    attempt=attempt,
                    max_retries=self._max_retries,
                    status_code=response.status_code,
                    is_transport_error=False,
                    idempotent=idempotent,
                ):
                    await asyncio.sleep(
                        transport.retry_delay(attempt=attempt, retry_after=retry_after)
                    )
                    attempt += 1
                    continue
                raise transport.error_from_response(
                    response.status_code, _payload(response), retry_after
                )

            return _payload(response)


def _payload(response: httpx.Response) -> dict[str, Any]:
    try:
        data = response.json()
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}
