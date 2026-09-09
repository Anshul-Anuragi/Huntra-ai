from abc import ABC, abstractmethod
from app.notifications.schemas import NotificationDeliveryResult, NotificationPayload


class BaseNotificationProvider(ABC):
    """Abstract interface for external notification delivery channels."""

    @abstractmethod
    async def send_notification(
        self,
        recipient: str,
        payload: NotificationPayload,
    ) -> NotificationDeliveryResult:
        """Deliver formatted notification message to target recipient."""
        pass
