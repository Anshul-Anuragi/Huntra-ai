from typing import List, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.schemas import DeterministicMatchToolResult
from app.services.matching_service import MatchingService


async def get_opportunity_matches(
    db: AsyncSession,
    user_id: UUID,
    opportunity_id: Optional[UUID] = None,
    limit: int = 10,
) -> List[DeterministicMatchToolResult]:
    """
    Run deterministic Stage-1 matching against candidate preferences.
    Evaluates rule-based scores (skills, role, location, experience, type, recency).
    """
    matching_response = await MatchingService.match_user_opportunities(
        db=db,
        user_id=user_id,
        opportunity_id=opportunity_id,
        include_ai=False,  # Keep Stage-1 tool pure; AI evaluation is orchestrated separately
    )

    results: List[DeterministicMatchToolResult] = []
    for item in matching_response.qualified_matches[:limit]:
        s1 = item.stage1_rule_match
        bd = s1.score_breakdown
        results.append(
            DeterministicMatchToolResult(
                opportunity_id=item.opportunity_id,
                title=item.title,
                company=item.company,
                total_score=s1.total_score,
                skills_score=bd.skills_score,
                matched_skills=s1.matched_skills,
                missing_skills=s1.missing_skills,
                role_score=bd.role_score,
                location_score=bd.location_score,
                experience_score=bd.experience_score,
                type_score=bd.type_score,
                recency_score=bd.recency_score,
                stage_2_eligible=s1.stage_2_eligible,
                disqualification_reasons=s1.reasons,
            )
        )

    return results
