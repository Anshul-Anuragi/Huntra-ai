import uuid
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional
from sqlalchemy import ARRAY, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base

if TYPE_CHECKING:
    from app.db.models.user import User


class UserPreference(Base):
    __tablename__ = "user_preferences"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    target_roles: Mapped[Optional[List[str]]] = mapped_column(ARRAY(Text), nullable=True)
    target_skills: Mapped[Optional[List[str]]] = mapped_column(ARRAY(Text), nullable=True)
    preferred_locations: Mapped[Optional[List[str]]] = mapped_column(ARRAY(Text), nullable=True)
    experience_levels: Mapped[Optional[List[str]]] = mapped_column(ARRAY(Text), nullable=True)
    opportunity_types: Mapped[Optional[List[str]]] = mapped_column(ARRAY(Text), nullable=True)
    remote_preference: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    minimum_match_score: Mapped[int] = mapped_column(Integer, default=70, server_default="70")
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="preferences")

