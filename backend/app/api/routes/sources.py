from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.db.models.source import VALID_SOURCE_TYPES
from app.schemas.ingestion import IngestionSummary
from app.schemas.source import SourceCreate, SourceRead, SourceUpdate
from app.services.ingestion_service import IngestionService
from app.services.source_service import SourceService

router = APIRouter(prefix="/sources", tags=["Sources"])


@router.get(
    "",
    response_model=List[SourceRead],
    summary="List Sources",
)
async def list_sources(
    active: Optional[bool] = Query(None, description="Filter by active status"),
    type: Optional[str] = Query(
        None,
        description=f"Filter by source type ({', '.join(VALID_SOURCE_TYPES)})",
    ),
    db: AsyncSession = Depends(get_db),
) -> List[SourceRead]:
    """Retrieve all monitored sources with optional filtering."""
    if type and type not in VALID_SOURCE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid source type '{type}'. Must be one of: {', '.join(VALID_SOURCE_TYPES)}",
        )
    sources = await SourceService.list_sources(db, active=active, source_type=type)
    return [SourceRead.model_validate(s) for s in sources]


@router.post(
    "",
    response_model=SourceRead,
    status_code=status.HTTP_201_CREATED,
    summary="Register Source",
)
async def create_source(
    source_in: SourceCreate,
    db: AsyncSession = Depends(get_db),
) -> SourceRead:
    """Register a new opportunity source platform."""
    source = await SourceService.create_source(db, source_in)
    return SourceRead.model_validate(source)


@router.get(
    "/{source_id}",
    response_model=SourceRead,
    summary="Get Source Details",
)
async def get_source(
    source_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> SourceRead:
    """Fetch details of a single source by UUID."""
    source = await SourceService.get_source_by_id(db, source_id)
    if not source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Source with ID {source_id} not found.",
        )
    return SourceRead.model_validate(source)


@router.patch(
    "/{source_id}",
    response_model=SourceRead,
    summary="Update Source",
)
async def update_source(
    source_id: UUID,
    source_in: SourceUpdate,
    db: AsyncSession = Depends(get_db),
) -> SourceRead:
    """Update settings or state for a source."""
    source = await SourceService.update_source(db, source_id, source_in)
    if not source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Source with ID {source_id} not found.",
        )
    return SourceRead.model_validate(source)


@router.delete(
    "/{source_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete Source",
)
async def delete_source(
    source_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> Response:
    """Delete a source and cascade to associated opportunities."""
    deleted = await SourceService.delete_source(db, source_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Source with ID {source_id} not found.",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{source_id}/ingest",
    response_model=IngestionSummary,
    summary="Trigger Source Ingestion",
)
async def ingest_source(
    source_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> IngestionSummary:
    """
    Trigger immediate ingestion for a specific source.
    Fetches raw listings, normalizes them into CanonicalOpportunity records,
    deduplicates against PostgreSQL, and updates source last_checked_at.
    """
    source = await SourceService.get_source_by_id(db, source_id)
    if not source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Source with ID {source_id} not found.",
        )
    if not source.active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Source '{source.name}' is inactive. Activate the source before triggering ingestion.",
        )

    try:
        summary = await IngestionService.ingest_source(db, source_id)
        return summary
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Source ingestion failed: {str(exc)}",
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unexpected error during source ingestion: {str(exc)}",
        )
