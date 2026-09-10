from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.notifications.schemas import NotificationDispatchSummary
from app.notifications.service import NotificationService
from app.schemas.notification import NotificationRead

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get(
    "",
    response_model=List[NotificationRead],
    status_code=status.HTTP_200_OK,
    summary="List notification audit logs",
    description="Retrieve notification delivery records filtered by user, status, or channel.",
)
async def list_notifications(
    user_id: Optional[UUID] = Query(None, description="Filter by target user UUID"),
    status: Optional[str] = Query(None, description="Filter by status ('pending', 'sent', 'failed')"),
    channel: Optional[str] = Query(None, description="Filter by channel ('telegram', 'email', 'discord')"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> List[NotificationRead]:
    items, _ = await NotificationService.list_notifications(
        db=db,
        user_id=user_id,
        status=status,
        channel=channel,
        limit=limit,
        offset=offset,
    )
    return items


@router.post(
    "/dispatch",
    response_model=NotificationDispatchSummary,
    status_code=status.HTTP_200_OK,
    summary="Dispatch notifications for qualified opportunities",
    description="Evaluate matching opportunities for a user and dispatch alerts for eligible candidates.",
)
async def dispatch_notifications(
    user_id: UUID = Query(..., description="Target user UUID to process"),
    opportunity_id: Optional[UUID] = Query(None, description="Optional specific opportunity to dispatch"),
    include_ai: bool = Query(False, description="Whether to include Stage-2 AI evaluation in alerts"),
    channel: str = Query("telegram", description="Delivery channel ('telegram', 'email', 'discord', 'whatsapp', 'push')"),
    recipient: Optional[str] = Query(None, description="Optional recipient override (e.g. chat_id)"),
    db: AsyncSession = Depends(get_db),
) -> NotificationDispatchSummary:
    return await NotificationService.dispatch_user_notifications(
        db=db,
        user_id=user_id,
        opportunity_id=opportunity_id,
        include_ai=include_ai,
        channel=channel,
        recipient=recipient,
    )
