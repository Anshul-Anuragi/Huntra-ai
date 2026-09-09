from datetime import datetime, timezone
from typing import List, Optional
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.source import Source
from app.schemas.source import SourceCreate, SourceUpdate


def _utcnow() -> datetime:
    """Return current naive UTC datetime for PostgreSQL timestamp without time zone."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class SourceService:
    @staticmethod
    async def list_sources(
        db: AsyncSession,
        active: Optional[bool] = None,
        source_type: Optional[str] = None,
    ) -> List[Source]:
        """List sources with optional filtering."""
        query = select(Source).order_by(Source.created_at.desc())
        if active is not None:
            query = query.where(Source.active == active)
        if source_type is not None:
            query = query.where(Source.type == source_type)
        result = await db.execute(query)
        return list(result.scalars().all())

    @staticmethod
    async def get_source_by_id(db: AsyncSession, source_id: UUID) -> Optional[Source]:
        """Fetch a single source by UUID."""
        result = await db.execute(select(Source).where(Source.id == source_id))
        return result.scalars().first()

    @staticmethod
    async def create_source(db: AsyncSession, source_in: SourceCreate) -> Source:
        """Create a new opportunity source."""
        now = _utcnow()
        source = Source(
            name=source_in.name,
            type=source_in.type,
            base_url=source_in.base_url,
            active=source_in.active,
            created_at=now,
            updated_at=now,
        )
        db.add(source)
        await db.flush()
        await db.refresh(source)
        return source

    @staticmethod
    async def update_source(
        db: AsyncSession,
        source_id: UUID,
        source_in: SourceUpdate,
    ) -> Optional[Source]:
        """Update source properties."""
        source = await SourceService.get_source_by_id(db, source_id)
        if not source:
            return None

        if source_in.name is not None:
            source.name = source_in.name
        if source_in.type is not None:
            source.type = source_in.type
        if source_in.base_url is not None:
            source.base_url = source_in.base_url
        if source_in.active is not None:
            source.active = source_in.active
        source.updated_at = _utcnow()

        await db.flush()
        await db.refresh(source)
        return source

    @staticmethod
    async def delete_source(db: AsyncSession, source_id: UUID) -> bool:
        """Delete a source and cascade to opportunities."""
        source = await SourceService.get_source_by_id(db, source_id)
        if not source:
            return False
        await db.delete(source)
        await db.flush()
        return True

