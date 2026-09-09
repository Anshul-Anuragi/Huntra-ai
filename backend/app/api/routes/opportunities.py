from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.db.models.opportunity import (
    VALID_OPPORTUNITY_STATUSES,
    VALID_OPPORTUNITY_TYPES,
)
from app.schemas.opportunity import (
    OpportunityCreate,
    OpportunityIngestResult,
    OpportunityListResponse,
    OpportunityRead,
)
from app.services.opportunity_service import OpportunityService

router = APIRouter(prefix="/opportunities", tags=["Opportunities"])


@router.get(
    "",
    response_model=OpportunityListResponse,
    summary="List Opportunities",
)
async def list_opportunities(
    source_id: Optional[UUID] = Query(None, description="Filter by source UUID"),
    opportunity_type: Optional[str] = Query(
        None,
        description=f"Filter by type ({', '.join(VALID_OPPORTUNITY_TYPES)})",
    ),
    status_filter: Optional[str] = Query(
        "active",
        alias="status",
        description=f"Filter by status ({', '.join(VALID_OPPORTUNITY_STATUSES)})",
    ),
    location: Optional[str] = Query(None, description="Substring search on location"),
    remote: Optional[bool] = Query(None, description="Filter by remote availability"),
    limit: int = Query(50, ge=1, le=100, description="Page limit (max 100)"),
    offset: int = Query(0, ge=0, description="Page offset"),
    db: AsyncSession = Depends(get_db),
) -> OpportunityListResponse:
    """Retrieve paginated opportunities with comprehensive filters."""
    if opportunity_type and opportunity_type not in VALID_OPPORTUNITY_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid opportunity_type '{opportunity_type}'. Must be one of: {', '.join(VALID_OPPORTUNITY_TYPES)}",
        )
    if status_filter and status_filter not in VALID_OPPORTUNITY_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status '{status_filter}'. Must be one of: {', '.join(VALID_OPPORTUNITY_STATUSES)}",
        )

    items, total = await OpportunityService.list_opportunities(
        db=db,
        source_id=source_id,
        opportunity_type=opportunity_type,
        status=status_filter,
        location=location,
        remote=remote,
        limit=limit,
        offset=offset,
    )

    return OpportunityListResponse(
        total=total,
        limit=limit,
        offset=offset,
        items=items,
    )


@router.get(
    "/{opportunity_id}",
    response_model=OpportunityRead,
    summary="Get Opportunity Details",
)
async def get_opportunity(
    opportunity_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> OpportunityRead:
    """Retrieve full details of an opportunity by UUID, including associated skill tags."""
    opp = await OpportunityService.get_opportunity_by_id(db, opportunity_id)
    if not opp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Opportunity with ID {opportunity_id} not found.",
        )
    return opp


@router.post(
    "",
    response_model=OpportunityIngestResult,
    summary="Ingest or Upsert Opportunity",
)
async def create_or_upsert_opportunity(
    opp_in: OpportunityCreate,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> OpportunityIngestResult:
    """
    Ingest a canonical opportunity.
    Performs multi-tier deduplication (source+external_id, URL, hash, title+company)
    and synchronizes required skills.
    """
    try:
        result = await OpportunityService.ingest_opportunity(db, opp_in)
        if result.action == "created":
            response.status_code = status.HTTP_201_CREATED
        else:
            response.status_code = status.HTTP_200_OK
        return result
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

