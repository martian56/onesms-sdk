from __future__ import annotations

import hashlib
import hmac
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from onesms._parsing import parse_datetime, to_int, to_str
from onesms.enums import DeliveryStatus, delivery_status, is_final_status

if TYPE_CHECKING:
    from datetime import datetime

DEFAULT_TOLERANCE_SECONDS = 300


def compute_signature(secret: str, timestamp: str, body: bytes) -> str:
    message = timestamp.encode() + b"." + body
    return hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()


def verify_signature(
    secret: str,
    timestamp: str,
    body: bytes,
    signature: str,
    *,
    tolerance_seconds: int = DEFAULT_TOLERANCE_SECONDS,
) -> bool:
    if not _timestamp_within_tolerance(timestamp, tolerance_seconds):
        return False
    expected = compute_signature(secret, timestamp, body)
    return hmac.compare_digest(expected, signature)


def _timestamp_within_tolerance(timestamp: str, tolerance_seconds: int) -> bool:
    try:
        sent = int(timestamp)
    except ValueError:
        return False
    return abs(time.time() - sent) <= tolerance_seconds


@dataclass(frozen=True)
class WebhookEvent:
    event: str
    message_id: str
    status_code: int
    status_text: str
    phone: str
    timestamp: datetime | None

    @property
    def status(self) -> DeliveryStatus | None:
        return delivery_status(self.status_code)

    @property
    def is_final(self) -> bool:
        return is_final_status(self.status_code)

    @classmethod
    def from_payload(cls, data: dict[str, Any]) -> WebhookEvent:
        return cls(
            event=to_str(data.get("event")),
            message_id=to_str(data.get("messageId")),
            status_code=to_int(data.get("statusCode")),
            status_text=to_str(data.get("statusText")),
            phone=to_str(data.get("phone")),
            timestamp=parse_datetime(data.get("timestamp")),
        )
