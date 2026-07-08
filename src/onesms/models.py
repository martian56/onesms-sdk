from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from onesms.enums import DeliveryStatus, delivery_status, is_final_status


@dataclass(frozen=True)
class ApiPermissions:
    otp: bool
    bulk: bool
    advertising: bool

    @classmethod
    def from_payload(cls, data: dict[str, Any]) -> ApiPermissions:
        return cls(
            otp=bool(data.get("otp")),
            bulk=bool(data.get("bulk")),
            advertising=bool(data.get("advertising")),
        )


@dataclass(frozen=True)
class Balance:
    balance: int
    apis: ApiPermissions

    @classmethod
    def from_payload(cls, data: dict[str, Any]) -> Balance:
        apis = data.get("apis")
        return cls(
            balance=_int(data.get("balance")),
            apis=ApiPermissions.from_payload(apis if isinstance(apis, dict) else {}),
        )


@dataclass(frozen=True)
class OtpResult:
    success: bool
    message_id: str
    cost: int
    balance: int

    @classmethod
    def from_payload(cls, data: dict[str, Any]) -> OtpResult:
        return cls(
            success=bool(data.get("success")),
            message_id=_str(data.get("messageId")),
            cost=_int(data.get("cost")),
            balance=_int(data.get("balance")),
        )


@dataclass(frozen=True)
class RejectedRecipient:
    number: str
    reason: str

    @classmethod
    def from_payload(cls, data: dict[str, Any]) -> RejectedRecipient:
        return cls(number=_str(data.get("number")), reason=_str(data.get("reason")))


@dataclass(frozen=True)
class SendResult:
    success: bool
    requested_count: int
    sent_count: int
    failed_count: int
    cost: int
    balance: int
    rejected: tuple[RejectedRecipient, ...] = ()
    message_ids: tuple[str, ...] = ()
    task_id: str | None = None
    refunded: int | None = None

    @classmethod
    def from_payload(cls, data: dict[str, Any]) -> SendResult:
        rejected_raw = data.get("rejected")
        rejected = (
            tuple(
                RejectedRecipient.from_payload(item)
                for item in rejected_raw
                if isinstance(item, dict)
            )
            if isinstance(rejected_raw, list)
            else ()
        )
        task_id = data.get("taskId")
        return cls(
            success=bool(data.get("success")),
            requested_count=_int(data.get("requestedCount")),
            sent_count=_int(data.get("sentCount")),
            failed_count=_int(data.get("failedCount")),
            cost=_int(data.get("cost")),
            balance=_int(data.get("balance")),
            rejected=rejected,
            message_ids=_str_tuple(data.get("messageIds")),
            task_id=task_id if isinstance(task_id, str) else None,
            refunded=_int_or_none(data.get("refunded")),
        )


@dataclass(frozen=True)
class MessageStatus:
    message_id: str
    status_code: int
    status_text: str
    date: datetime | None

    @property
    def status(self) -> DeliveryStatus | None:
        return delivery_status(self.status_code)

    @property
    def is_final(self) -> bool:
        return is_final_status(self.status_code)

    @classmethod
    def from_payload(cls, data: dict[str, Any]) -> MessageStatus:
        return cls(
            message_id=_str(data.get("messageId")),
            status_code=_int(data.get("statusCode")),
            status_text=_str(data.get("statusText")),
            date=_parse_datetime(data.get("date")),
        )


@dataclass(frozen=True)
class RecipientStatus:
    message_id: str
    phone: str
    status_code: int
    status_text: str
    date: datetime | None

    @property
    def status(self) -> DeliveryStatus | None:
        return delivery_status(self.status_code)

    @property
    def is_final(self) -> bool:
        return is_final_status(self.status_code)

    @classmethod
    def from_payload(cls, data: dict[str, Any]) -> RecipientStatus:
        return cls(
            message_id=_str(data.get("messageId")),
            phone=_str(data.get("phone")),
            status_code=_int(data.get("statusCode")),
            status_text=_str(data.get("statusText")),
            date=_parse_datetime(data.get("date")),
        )


@dataclass(frozen=True)
class TaskStatus:
    task_id: str
    channel: str
    requested_count: int
    sent_count: int
    failed_count: int
    messages: tuple[RecipientStatus, ...] = ()

    @classmethod
    def from_payload(cls, data: dict[str, Any]) -> TaskStatus:
        messages_raw = data.get("messages")
        messages = (
            tuple(
                RecipientStatus.from_payload(item)
                for item in messages_raw
                if isinstance(item, dict)
            )
            if isinstance(messages_raw, list)
            else ()
        )
        return cls(
            task_id=_str(data.get("taskId")),
            channel=_str(data.get("channel")),
            requested_count=_int(data.get("requestedCount")),
            sent_count=_int(data.get("sentCount")),
            failed_count=_int(data.get("failedCount")),
            messages=messages,
        )


def _int(value: object) -> int:
    if isinstance(value, bool):
        return 0
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return 0
    return 0


def _int_or_none(value: object) -> int | None:
    return None if value is None else _int(value)


def _str(value: object) -> str:
    return value if isinstance(value, str) else ""


def _str_tuple(value: object) -> tuple[str, ...]:
    if isinstance(value, list):
        return tuple(str(item) for item in value)
    return ()


def _parse_datetime(value: object) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
