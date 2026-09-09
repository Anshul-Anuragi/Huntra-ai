import uuid
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional
from sqlalchemy import Boolean, CheckConstraint, DateTime, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base

if TYPE_CHECKING:
    from app.db.models.opportunity import Opportunity


VALID_SOURCE_TYPES = [
    "job_portal",
    "company_career",
    "hackathon",
    "internship",
    "competition",
    "other",
]


class Source(Base):
    __tablename__ = "sources"
    __table_args__ = (
        CheckConstraint(
            f"type IN ({', '.join(repr(t) for t in VALID_SOURCE_TYPES)})",
            name="sources_type_check",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    type: Mapped[str] = mapped_column(String(50), nullable=False)
    base_url: Mapped[str] = mapped_column(Text, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    last_checked_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    # Relationships
    opportunities: Mapped[List["Opportunity"]] = relationship(
        "Opportunity",
        back_populates="source",
        cascade="all, delete-orphan",
    )

