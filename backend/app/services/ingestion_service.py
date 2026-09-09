import logging
import time
from typing import Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.source import Source
from app.ingestion.adapters.job_opportunities_api import JobOpportunitiesApiAdapter
from app.ingestion.base import BaseSourceAdapter
from app.ingestion.normalizer import normalize_job_opportunities_api_item
from app.schemas.ingestion import IngestionSummary
from app.services.opportunity_service import OpportunityService, _utcnow
from app.services.source_service import SourceService

logger = logging.getLogger(__name__)


class IngestionService:
    @staticmethod
    def get_adapter_for_source(source: Source) -> BaseSourceAdapter:
        """Resolve and instantiate the correct source adapter based on source configuration."""
        # Standard Job Opportunities API adapter (handles https://api.jobopportunitiesapi.org and job portals)
        return JobOpportunitiesApiAdapter(
            source_id=source.id,
            base_url=source.base_url,
        )

    @staticmethod
    async def ingest_source(db: AsyncSession, source_id: UUID) -> IngestionSummary:
        """
        Execute full ingestion cycle for a configured source:
        1. Fetch raw listings from external API adapter
        2. Normalize each listing into CanonicalOpportunity schema
        3. Deduplicate and upsert into PostgreSQL
        4. Synchronize skill tags
        5. Update source last_checked_at timestamp
        """
        start_time = time.perf_counter()

        source = await SourceService.get_source_by_id(db, source_id)
        if not source:
            raise ValueError(f"Source with ID {source_id} not found.")

        if not source.active:
            raise ValueError(f"Source '{source.name}' is currently inactive. Ingestion skipped.")

        adapter = IngestionService.get_adapter_for_source(source)
        logger.info(f"Starting ingestion for source '{source.name}' (ID: {source_id})")

        # 1. Fetch and parse raw items from adapter
        raw_items = await adapter.run()
        fetched_count = len(raw_items)
        valid_count = 0
        created_count = 0
        updated_count = 0
        skipped_count = 0
        failed_count = 0

        # 2. Process each listing
        for raw_item in raw_items:
            try:
                opp_create = normalize_job_opportunities_api_item(raw_item, source_id=source.id)
                valid_count += 1
            except Exception as norm_exc:
                logger.warning(f"Normalization failed for item in source '{source.name}': {norm_exc}")
                failed_count += 1
                continue

            try:
                ingest_result = await OpportunityService.ingest_opportunity(db, opp_create)
                if ingest_result.action == "created":
                    created_count += 1
                elif ingest_result.action == "updated":
                    updated_count += 1
                else:  # duplicate
                    skipped_count += 1
            except Exception as save_exc:
                logger.error(f"Failed to upsert opportunity '{opp_create.title}': {save_exc}")
                failed_count += 1

        # 3. Update source last_checked_at
        source.last_checked_at = _utcnow()
        await db.flush()

        duration_ms = int((time.perf_counter() - start_time) * 1000)
        logger.info(
            f"Ingestion completed for '{source.name}' in {duration_ms}ms: "
            f"fetched={fetched_count}, created={created_count}, updated={updated_count}, "
            f"skipped={skipped_count}, failed={failed_count}"
        )

        return IngestionSummary(
            source_id=source.id,
            source_name=source.name,
            fetched=fetched_count,
            valid=valid_count,
            created=created_count,
            updated=updated_count,
            skipped=skipped_count,
            failed=failed_count,
            duration_ms=duration_ms,
            message=(
                f"Successfully ingested from '{source.name}'. "
                f"Created {created_count}, updated {updated_count}, skipped {skipped_count} duplicates."
            ),
        )

