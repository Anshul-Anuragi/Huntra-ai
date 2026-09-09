from datetime import datetime
from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel, Field

from app.schemas.notification import NotificationRead


class NotificationPayload(BaseModel):
    """Clean data contract for formatted notification messages."""
    opportunity_id: UUID
    opportunity_title: str
    company: Optional[str] = None
    location: Optional[str] = None
    opportunity_type: str = "job"
    url: str
    stage1_score: float = Field(..., ge=0.0, le=100.0)
    stage2_score: Optional[int] = Field(None, ge=0, le=100)
    recommendation: Optional[str] = None
    urgency: Optional[str] = None
    skills: List[str] = Field(default_factory=list)
    why_matched: Optional[str] = None
    deadline: Optional[str] = None


class NotificationDeliveryResult(BaseModel):
    """Result of dispatch attempt to a notification provider."""
    success: bool
    channel: str
    recipient: str
    message_id: Optional[str] = None
    error: Optional[str] = None
    sent_at: Optional[datetime] = None


class NotificationDispatchSummary(BaseModel):
    """Summary of batch notification dispatch run for a user."""
    user_id: UUID
    evaluated_count: int
    qualified_count: int
    sent_count: int
    skipped_duplicate_count: int
    failed_count: int
    notifications: List[NotificationRead]
