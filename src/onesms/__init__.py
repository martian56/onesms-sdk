from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

from onesms.async_client import AsyncClient
from onesms.client import Client
from onesms.enums import (
    Channel,
    DeliveryStatus,
    delivery_status,
    is_final_status,
)
from onesms.errors import (
    AuthenticationError,
    BadRequestError,
    ConflictError,
    InsufficientBalanceError,
    NotFoundError,
    OneSmsAPIError,
    OneSmsConnectionError,
    OneSmsError,
    OneSmsValidationError,
    PermissionDeniedError,
    RateLimitError,
    ServerError,
)
from onesms.models import (
    ApiPermissions,
    Balance,
    MessageStatus,
    OtpResult,
    RecipientStatus,
    RejectedRecipient,
    SendResult,
    TaskStatus,
)
from onesms.webhooks import (
    WebhookEvent,
    compute_signature,
    verify_signature,
)

try:
    __version__ = version("onesms")
except PackageNotFoundError:  # running from a source tree without an install
    __version__ = "0.0.0+unknown"

__all__ = [
    "ApiPermissions",
    "AsyncClient",
    "AuthenticationError",
    "BadRequestError",
    "Balance",
    "Channel",
    "Client",
    "ConflictError",
    "DeliveryStatus",
    "InsufficientBalanceError",
    "MessageStatus",
    "NotFoundError",
    "OneSmsAPIError",
    "OneSmsConnectionError",
    "OneSmsError",
    "OneSmsValidationError",
    "OtpResult",
    "PermissionDeniedError",
    "RateLimitError",
    "RecipientStatus",
    "RejectedRecipient",
    "SendResult",
    "ServerError",
    "TaskStatus",
    "WebhookEvent",
    "__version__",
    "compute_signature",
    "delivery_status",
    "is_final_status",
    "verify_signature",
]
