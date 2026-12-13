from typing import Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.schemas import CandidateProfileToolResult
from app.services.user_service import UserService


async def get_candidate_preferences(
    db: AsyncSession,
    user_id: UUID,
) -> Optional[CandidateProfileToolResult]:
    """
    Retrieve candidate profile and configured career preferences.
    Safely abstracts user model and preference relationships for agent tools.
    """
    user = await UserService.get_user_by_id(db, user_id)
    if not user:
        return None

    prefs = await UserService.get_user_preferences(db, user_id)
    if not prefs:
        # Return sensible defaults if preferences record does not exist
        return CandidateProfileToolResult(
            user_id=user.id,
            name=user.name,
            email=user.email,
            target_roles=[],
            target_skills=[],
            preferred_locations=[],
            experience_levels=[],
            opportunity_types=[],
            remote_preference="any",
            minimum_match_score=70.0,
        )

    return CandidateProfileToolResult(
        user_id=user.id,
        name=user.name,
        email=user.email,
        target_roles=prefs.target_roles or [],
        target_skills=prefs.target_skills or [],
        preferred_locations=prefs.preferred_locations or [],
        experience_levels=prefs.experience_levels or [],
        opportunity_types=prefs.opportunity_types or [],
        remote_preference=prefs.remote_preference or "any",
        minimum_match_score=prefs.minimum_match_score if prefs.minimum_match_score is not None else 70.0,
    )

