from datetime import datetime
from typing import List, Optional
from uuid import UUID
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.ai.base import BaseAIProvider
from app.ai.service import AIService
from app.db.models.opportunity import Opportunity
from app.matching.matcher import calculate_match
from app.matching.schemas import (
    OpportunityMatchEvaluation,
    UserMatchingResponse,
)
from app.services.user_service import UserService


class MatchingService:
    @staticmethod
    async def match_user_opportunities(
        db: AsyncSession,
        user_id: UUID,
        opportunity_id: Optional[UUID] = None,
        include_ai: bool = False,
        now: Optional[datetime] = None,
        ai_provider: Optional[BaseAIProvider] = None,
    ) -> UserMatchingResponse:
        """
        Evaluate active opportunities against a user's preferences.
        Runs Stage-1 deterministic matching, and if include_ai=True, triggers
        Stage-2 AI semantic evaluation ONLY for opportunities that qualify (stage_2_eligible=True).
        """
        user = await UserService.get_user_by_id(db, user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User with id '{user_id}' not found.",
            )

        preferences = await UserService.get_user_preferences(db, user_id)
        if not preferences:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Preferences for user with id '{user_id}' not found.",
            )

        if opportunity_id:
            stmt = (
                select(Opportunity)
                .options(selectinload(Opportunity.skills))
                .where(Opportunity.id == opportunity_id)
            )
            res = await db.execute(stmt)
            opportunities = list(res.scalars().all())
            if not opportunities:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Opportunity with id '{opportunity_id}' not found.",
                )
        else:
            stmt = (
                select(Opportunity)
                .options(selectinload(Opportunity.skills))
                .where(Opportunity.status == "active")
                .order_by(Opportunity.created_at.desc())
            )
            res = await db.execute(stmt)
            opportunities = list(res.scalars().all())

        evaluated_matches: List[OpportunityMatchEvaluation] = []

        for opp in opportunities:
            stage1_match = calculate_match(opp, preferences, now=now)
            
            stage2_eval = None
            # HARD RULE: AI evaluation ONLY executes when include_ai is True AND stage_2_eligible is True
            if include_ai and stage1_match.stage_2_eligible:
                stage2_eval = await AIService.evaluate_opportunity(
                    opportunity=opp,
                    preferences=preferences,
                    provider=ai_provider,
                )

            eval_record = OpportunityMatchEvaluation(
                opportunity_id=opp.id,
                title=opp.title,
                company=opp.company,
                stage1_rule_match=stage1_match,
                stage2_ai_evaluation=stage2_eval,
                qualified_for_notification=stage1_match.stage_2_eligible,
            )
            evaluated_matches.append(eval_record)

        # Sort matches by highest total score first
        evaluated_matches.sort(key=lambda m: m.stage1_rule_match.total_score, reverse=True)

        return UserMatchingResponse(
            user_id=user_id,
            evaluated_count=len(opportunities),
            qualified_matches=evaluated_matches,
        )


