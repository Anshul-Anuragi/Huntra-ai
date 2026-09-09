import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional
from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base

if TYPE_CHECKING:
    from app.db.models.user import User
    from app.db.models.opportunity import Opportunity


VALID_NOTIFICATION_CHANNELS = [
    "email",
    "telegram",
    "discord",
    "whatsapp",
    "push",
]

VALID_NOTIFICATION_STATUSES = [
    "pending",
    "sent",
    "failed",
]


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (
        CheckConstraint(
            f"channel IN ({', '.join(repr(c) for c in VALID_NOTIFICATION_CHANNELS)})",
            name="notifications_channel_check",
        ),
        CheckConstraint(
            f"status IN ({', '.join(repr(s) for s in VALID_NOTIFICATION_STATUSES)})",
            name="notifications_status_check",
        ),
        UniqueConstraint(
            "user_id",
            "opportunity_id",
            "channel",
            name="unique_user_opportunity_channel",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    opportunity_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("opportunities.id", ondelete="CASCADE"),
        nullable=False,
    )
    channel: Mapped[str] = mapped_column(String(30), nullable=False)
    status: Mapped[str] = mapped_column(
        String(30),
        default="pending",
        server_default="pending",
    )
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime, server_default=func.now())

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="notifications")
    opportunity: Mapped["Opportunity"] = relationship("Opportunity", back_populates="notifications")

