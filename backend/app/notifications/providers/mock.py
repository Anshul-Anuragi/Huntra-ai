from datetime import datetime, timezone
from typing import List
from app.notifications.base import BaseNotificationProvider
from app.notifications.schemas import NotificationDeliveryResult, NotificationPayload


class MockNotificationProvider(BaseNotificationProvider):
    """
    Mock notification provider for offline development and deterministic unit testing.
    """

    def __init__(self, should_fail: bool = False, channel_name: str = "mock"):
        self.should_fail = should_fail
        self.channel_name = channel_name
        self.sent_messages: List[dict] = []

    async def send_notification(
        self,
        recipient: str,
        payload: NotificationPayload,
    ) -> NotificationDeliveryResult:
        if self.should_fail:
            return NotificationDeliveryResult(
                success=False,
                channel=self.channel_name,
                recipient=recipient,
                error="Simulated provider dispatch failure.",
            )

        msg_record = {
            "recipient": recipient,
            "opportunity_id": payload.opportunity_id,
            "title": payload.opportunity_title,
            "score": payload.stage1_score,
            "sent_at": datetime.now(timezone.utc),
        }
        self.sent_messages.append(msg_record)

        return NotificationDeliveryResult(
            success=True,
            channel=self.channel_name,
            recipient=recipient,
            message_id=f"mock-{len(self.sent_messages)}",
            sent_at=datetime.now(timezone.utc),
        )
