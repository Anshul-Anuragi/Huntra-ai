from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.db.models.notification import (
    VALID_NOTIFICATION_CHANNELS,
    VALID_NOTIFICATION_STATUSES,
)


class NotificationBase(BaseModel):
    user_id: UUID = Field(..., description="Target user UUID")
    opportunity_id: UUID = Field(..., description="Opportunity UUID")
    channel: str = Field(
        ...,
        description=f"Delivery channel, one of: {', '.join(VALID_NOTIFICATION_CHANNELS)}",
    )
    status: str = Field(
        default="pending",
        description=f"Status, one of: {', '.join(VALID_NOTIFICATION_STATUSES)}",
    )

    @field_validator("channel")
    @classmethod
    def validate_channel(cls, v: str) -> str:
        if v not in VALID_NOTIFICATION_CHANNELS:
            raise ValueError(
                f"Invalid notification channel '{v}'. Must be one of: {', '.join(VALID_NOTIFICATION_CHANNELS)}"
            )
        return v

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        if v not in VALID_NOTIFICATION_STATUSES:
            raise ValueError(
                f"Invalid notification status '{v}'. Must be one of: {', '.join(VALID_NOTIFICATION_STATUSES)}"
            )
        return v


class NotificationCreate(NotificationBase):
    pass


class NotificationRead(NotificationBase):
    id: UUID
    sent_at: Optional[datetime] = None
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

