from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.matching.schemas import UserMatchingResponse
from app.services.matching_service import MatchingService

router = APIRouter(prefix="/matching", tags=["Matching & Evaluation"])


@router.post(
    "/users/{user_id}",
    response_model=UserMatchingResponse,
    status_code=status.HTTP_200_OK,
    summary="Run opportunity matching for user",
    description="Run Stage 1 deterministic matching (and conditional Stage 2 AI evaluation) for a given user.",
)
async def match_user(
    user_id: UUID,
    opportunity_id: Optional[UUID] = Query(
        None,
        description="Optional ID of specific opportunity to evaluate. If omitted, all active opportunities are matched.",
    ),
    include_ai: bool = Query(
        False,
        description="Whether to trigger Stage 2 AI evaluation for matches meeting the minimum score threshold.",
    ),
    db: AsyncSession = Depends(get_db),
) -> UserMatchingResponse:
    """Evaluate active opportunities against user preferences."""
    return await MatchingService.match_user_opportunities(
        db=db,
        user_id=user_id,
        opportunity_id=opportunity_id,
        include_ai=include_ai,
    )

