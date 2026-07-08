from __future__ import annotations

from enum import Enum, IntEnum


class DeliveryStatus(IntEnum):
    PENDING = 0
    SENT_TO_OPERATOR = 1
    DELIVERED = 2
    EXPIRED = 3
    UNDELIVERED = 5
    REJECTED = 8
    OPERATOR_UNREACHABLE = 9

    @property
    def is_final(self) -> bool:
        return self in _FINAL_STATUSES


_FINAL_STATUSES = frozenset(
    {
        DeliveryStatus.DELIVERED,
        DeliveryStatus.EXPIRED,
        DeliveryStatus.UNDELIVERED,
        DeliveryStatus.REJECTED,
        DeliveryStatus.OPERATOR_UNREACHABLE,
    }
)


class Channel(str, Enum):
    NOTIFICATION = "notification"
    ADVERTISING = "advertising"


def delivery_status(code: int) -> DeliveryStatus | None:
    try:
        return DeliveryStatus(code)
    except ValueError:
        return None


def is_final_status(code: int) -> bool:
    status = delivery_status(code)
    return status is not None and status.is_final
