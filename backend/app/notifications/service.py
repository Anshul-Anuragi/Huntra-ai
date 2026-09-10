from datetime import datetime, timezone
import logging
from typing import List, Optional, Tuple
from uuid import UUID
from fastapi import HTTPException, status as http_status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.db.models.notification import Notification, VALID_NOTIFICATION_CHANNELS
from app.db.models.opportunity import Opportunity
from app.notifications.base import BaseNotificationProvider
from app.notifications.providers.mock import MockNotificationProvider
from app.notifications.providers.telegram import TelegramNotificationProvider
from app.notifications.schemas import (
    NotificationDispatchSummary,
    NotificationPayload,
)
from app.schemas.notification import NotificationRead
from app.services.matching_service import MatchingService
from app.services.user_service import UserService

logger = logging.getLogger(__name__)


def _utcnow() -> datetime:
    """Return naive UTC datetime for PostgreSQL."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class NotificationService:
    """
    Idempotent notification dispatch and audit service.
    Coordinates candidate qualification, provider delivery, and database status tracking.
    """

    @staticmethod
    def get_provider(
        channel: str = "telegram",
        provider_override: Optional[BaseNotificationProvider] = None,
    ) -> BaseNotificationProvider:
        """Resolve active notification provider."""
        if provider_override is not None:
            return provider_override

        active_type = (settings.NOTIFICATION_PROVIDER or "telegram").lower()
        if active_type == "telegram" or channel == "telegram":
            return TelegramNotificationProvider(
                bot_token=settings.TELEGRAM_BOT_TOKEN,
                default_chat_id=settings.TELEGRAM_CHAT_ID,
                timeout=settings.NOTIFICATION_TIMEOUT_SECONDS,
            )
        elif active_type == "mock" or channel == "mock":
            return MockNotificationProvider()
        else:
            return MockNotificationProvider()

    @classmethod
    async def dispatch_user_notifications(
        cls,
        db: AsyncSession,
        user_id: UUID,
        opportunity_id: Optional[UUID] = None,
        include_ai: bool = False,
        channel: str = "telegram",
        recipient: Optional[str] = None,
        provider_override: Optional[BaseNotificationProvider] = None,
    ) -> NotificationDispatchSummary:
        """
        Idempotent notification dispatch for Stage-1 eligible opportunities.
        Guarantees that sent notifications are not re-sent.
        """
        # Validate channel against supported DB channels
        if channel not in VALID_NOTIFICATION_CHANNELS:
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid channel '{channel}'. Supported channels: {', '.join(VALID_NOTIFICATION_CHANNELS)}",
            )

        # Validate user exists
        user = await UserService.get_user_by_id(db, user_id)
        if not user:
            raise HTTPException(
                status_code=http_status.HTTP_404_NOT_FOUND,
                detail=f"User '{user_id}' not found.",
            )

        # 1. Run matching engine
        matching_res = await MatchingService.match_user_opportunities(
            db=db,
            user_id=user_id,
            opportunity_id=opportunity_id,
            include_ai=include_ai,
        )

        provider = cls.get_provider(channel=channel, provider_override=provider_override)
        target_recipient = recipient or settings.TELEGRAM_CHAT_ID or str(user_id)

        sent_count = 0
        skipped_count = 0
        failed_count = 0
        processed_notifications: List[NotificationRead] = []

        # 2. Filter qualified candidates (stage_2_eligible == True)
        qualified_matches = [
            m for m in matching_res.qualified_matches
            if m.stage1_rule_match.stage_2_eligible
        ]

        for match in qualified_matches:
            # Check existing notification record for idempotency
            stmt = select(Notification).where(
                Notification.user_id == user_id,
                Notification.opportunity_id == match.opportunity_id,
                Notification.channel == channel,
            )
            res = await db.execute(stmt)
            existing_notif = res.scalars().first()

            # If already sent successfully, skip duplicate dispatch
            if existing_notif and existing_notif.status == "sent":
                skipped_count += 1
                processed_notifications.append(NotificationRead.model_validate(existing_notif))
                continue

            # Fetch full opportunity details for rich message
            opp_stmt = select(Opportunity).where(Opportunity.id == match.opportunity_id)
            opp_res = await db.execute(opp_stmt)
            opp_obj = opp_res.scalars().first()
            if not opp_obj:
                continue

            if not existing_notif:
                notif_record = Notification(
                    user_id=user_id,
                    opportunity_id=match.opportunity_id,
                    channel=channel,
                    status="pending",
                )
                db.add(notif_record)
                await db.flush()
            else:
                notif_record = existing_notif
                notif_record.status = "pending"
                await db.flush()

            # Format notification payload
            rec_val = None
            urg_val = None
            s2_score = None
            if match.stage2_ai_evaluation:
                s2_score = match.stage2_ai_evaluation.relevance_score
                rec_val = getattr(match.stage2_ai_evaluation.recommendation, "value", str(match.stage2_ai_evaluation.recommendation))
                urg_val = getattr(match.stage2_ai_evaluation.application_urgency, "value", str(match.stage2_ai_evaluation.application_urgency))

            why_text = match.stage1_rule_match.reasons[0] if match.stage1_rule_match.reasons else "Direct criteria match"
            if match.stage2_ai_evaluation and match.stage2_ai_evaluation.key_reasons:
                why_text = match.stage2_ai_evaluation.key_reasons[0]

            payload = NotificationPayload(
                opportunity_id=match.opportunity_id,
                opportunity_title=opp_obj.title,
                company=opp_obj.company,
                location=opp_obj.location,
                opportunity_type=opp_obj.opportunity_type,
                url=opp_obj.url,
                stage1_score=match.stage1_rule_match.total_score,
                stage2_score=s2_score,
                recommendation=rec_val,
                urgency=urg_val,
                skills=match.stage1_rule_match.matched_skills,
                why_matched=why_text,
                deadline=str(opp_obj.application_deadline) if opp_obj.application_deadline else None,
            )

            # Attempt delivery
            delivery = await provider.send_notification(
                recipient=target_recipient,
                payload=payload,
            )

            if delivery.success:
                notif_record.status = "sent"
                notif_record.sent_at = _utcnow()
                sent_count += 1
            else:
                notif_record.status = "failed"
                failed_count += 1
                logger.warning(
                    f"Notification delivery failed for user {user_id}, opp {match.opportunity_id}: {delivery.error}"
                )

            await db.flush()
            processed_notifications.append(NotificationRead.model_validate(notif_record))

        return NotificationDispatchSummary(
            user_id=user_id,
            evaluated_count=matching_res.evaluated_count,
            qualified_count=len(qualified_matches),
            sent_count=sent_count,
            skipped_duplicate_count=skipped_count,
            failed_count=failed_count,
            notifications=processed_notifications,
        )

    @staticmethod
    async def list_notifications(
        db: AsyncSession,
        user_id: Optional[UUID] = None,
        status: Optional[str] = None,
        channel: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[NotificationRead], int]:
        """Query notification audit log with filtering and pagination."""
        limit = min(max(1, limit), settings.MAX_PAGE_LIMIT)
        offset = max(0, offset)

        query = select(Notification)
        count_query = select(func.count(Notification.id))

        if user_id is not None:
            query = query.where(Notification.user_id == user_id)
            count_query = count_query.where(Notification.user_id == user_id)
        if status is not None:
            query = query.where(Notification.status == status)
            count_query = count_query.where(Notification.status == status)
        if channel is not None:
            query = query.where(Notification.channel == channel)
            count_query = count_query.where(Notification.channel == channel)

        total_res = await db.execute(count_query)
        total = total_res.scalar() or 0

        query = query.order_by(Notification.created_at.desc()).offset(offset).limit(limit)
        items_res = await db.execute(query)
        notifications = items_res.scalars().all()

        return [NotificationRead.model_validate(n) for n in notifications], total
