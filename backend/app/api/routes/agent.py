from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.schemas import AgentQueryRequest, AgentRecommendationResponse
from app.agent.service import AgentService
from app.db.database import get_db

router = APIRouter(prefix="/agent", tags=["AI Agent"])


@router.post(
    "/recommendations",
    response_model=AgentRecommendationResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate personalized opportunity recommendations via AI Agent",
    description="Invokes the Opportunity Intelligence Agent to analyze candidate preferences, deterministic match scores, and semantic evaluations to produce tailored career guidance and ranked recommendations.",
)
async def generate_recommendations(
    request: AgentQueryRequest,
    db: AsyncSession = Depends(get_db),
) -> AgentRecommendationResponse:
    return await AgentService.recommend(db=db, request=request)


@router.get(
    "/users/{user_id}/recommendations",
    response_model=AgentRecommendationResponse,
    status_code=status.HTTP_200_OK,
    summary="Convenience GET endpoint for candidate opportunity recommendations",
    description="Quick retrieval endpoint for frontend dashboards and n8n workflows providing structured agent recommendations.",
)
async def get_user_recommendations(
    user_id: UUID,
    query: Optional[str] = Query(default=None, description="Optional natural language guidance or question"),
    opportunity_id: Optional[UUID] = Query(default=None, description="Optional specific opportunity to target"),
    limit: int = Query(default=5, ge=1, le=20, description="Max recommendations to return"),
    include_stage2_ai: bool = Query(default=True, description="Whether to include Stage-2 AI semantic evaluation"),
    db: AsyncSession = Depends(get_db),
) -> AgentRecommendationResponse:
    req = AgentQueryRequest(
        user_id=user_id,
        query=query,
        opportunity_id=opportunity_id,
        limit=limit,
        include_stage2_ai=include_stage2_ai,
    )
    return await AgentService.recommend(db=db, request=req)

