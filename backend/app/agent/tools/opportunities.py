from typing import List, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.schemas import OpportunityItemToolResult
from app.services.opportunity_service import OpportunityService


async def search_opportunities(
    db: AsyncSession,
    opportunity_type: Optional[str] = None,
    remote: Optional[bool] = None,
    location: Optional[str] = None,
    limit: int = 20,
    offset: int = 0,
) -> List[OpportunityItemToolResult]:
    """
    Search and filter active opportunities from the canonical database.
    Abstracts OpportunityService into typed OpportunityItemToolResult objects.
    """
    opportunities, _ = await OpportunityService.list_opportunities(
        db=db,
        opportunity_type=opportunity_type,
        status="active",
        remote=remote,
        location=location,
        limit=limit,
        offset=offset,
    )

    results = []
    for opp in opportunities:
        results.append(
            OpportunityItemToolResult(
                id=opp.id,
                title=opp.title,
                company=opp.company,
                opportunity_type=opp.opportunity_type,
                location=opp.location,
                remote=opp.remote,
                experience_level=opp.experience_level,
                skills=opp.skills or [],
                url=opp.url,
                application_deadline=opp.application_deadline,
            )
        )
    return results

