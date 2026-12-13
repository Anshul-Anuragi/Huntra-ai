import logging
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.agent import OpportunityAgent
from app.agent.schemas import AgentQueryRequest, AgentRecommendationResponse
from app.ai.base import BaseAIProvider

logger = logging.getLogger(__name__)


class AgentService:
    """
    High-level service interface for the Opportunity Intelligence Agent.
    Coordinates agent lifecycle, database session binding, and error isolation.
    """

    @classmethod
    async def recommend(
        cls,
        db: AsyncSession,
        request: AgentQueryRequest,
        ai_provider: Optional[BaseAIProvider] = None,
    ) -> AgentRecommendationResponse:
        agent = OpportunityAgent(ai_provider=ai_provider)
        return await agent.run(db=db, request=request)

