from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from onesms._parsing import parse_datetime as _parse_datetime
from onesms._parsing import to_int, to_int_or_none, to_str, to_str_tuple
from onesms.enums import DeliveryStatus, delivery_status, is_final_status

if TYPE_CHECKING:
    from datetime import datetime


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
            balance=to_int(data.get("balance")),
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
            message_id=to_str(data.get("messageId")),
            cost=to_int(data.get("cost")),
            balance=to_int(data.get("balance")),
        )


@dataclass(frozen=True)
class RejectedRecipient:
    number: str
    reason: str

    @classmethod
    def from_payload(cls, data: dict[str, Any]) -> RejectedRecipient:
        return cls(number=to_str(data.get("number")), reason=to_str(data.get("reason")))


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
            requested_count=to_int(data.get("requestedCount")),
            sent_count=to_int(data.get("sentCount")),
            failed_count=to_int(data.get("failedCount")),
            cost=to_int(data.get("cost")),
            balance=to_int(data.get("balance")),
            rejected=rejected,
            message_ids=to_str_tuple(data.get("messageIds")),
            task_id=task_id if isinstance(task_id, str) else None,
            refunded=to_int_or_none(data.get("refunded")),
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
            message_id=to_str(data.get("messageId")),
            status_code=to_int(data.get("statusCode")),
            status_text=to_str(data.get("statusText")),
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
            message_id=to_str(data.get("messageId")),
            phone=to_str(data.get("phone")),
            status_code=to_int(data.get("statusCode")),
            status_text=to_str(data.get("statusText")),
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
            task_id=to_str(data.get("taskId")),
            channel=to_str(data.get("channel")),
            requested_count=to_int(data.get("requestedCount")),
            sent_count=to_int(data.get("sentCount")),
            failed_count=to_int(data.get("failedCount")),
            messages=messages,
        )
