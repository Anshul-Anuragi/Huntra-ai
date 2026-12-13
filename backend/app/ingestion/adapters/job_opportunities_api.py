import logging
from typing import Any, List
import httpx

from app.ingestion.base import BaseSourceAdapter

logger = logging.getLogger(__name__)


class JobOpportunitiesApiAdapter(BaseSourceAdapter):
    """
    Source adapter for Job Opportunities API (https://api.jobopportunitiesapi.org).
    Fetches live listings via GET /public/jobs.
    """

    PUBLIC_JOBS_ENDPOINT = "/public/jobs"

    async def fetch(self) -> Any:
        """Call the Job Opportunities API public jobs endpoint."""
        url = f"{self.base_url}{self.PUBLIC_JOBS_ENDPOINT}" if not self.base_url.endswith(self.PUBLIC_JOBS_ENDPOINT) else self.base_url
        logger.info(f"Fetching job opportunities from: {url}")

        headers = {
            "User-Agent": "OpportunityRadar/0.1.0",
            "Accept": "application/json",
        }

        try:
            async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
                response = await client.get(url, headers=headers)
                response.raise_for_status()
                return response.json()
        except httpx.HTTPStatusError as exc:
            logger.error(f"Job Opportunities API returned HTTP error {exc.response.status_code}: {exc}")
            raise RuntimeError(f"HTTP {exc.response.status_code} error from source API") from exc
        except httpx.RequestError as exc:
            logger.error(f"Network error while connecting to Job Opportunities API: {exc}")
            raise RuntimeError(f"Network error connecting to source API: {str(exc)}") from exc
        except Exception as exc:
            logger.error(f"Unexpected error fetching from Job Opportunities API: {exc}")
            raise RuntimeError(f"Unexpected error fetching source data: {str(exc)}") from exc

    def parse(self, raw_data: Any) -> List[dict]:
        """Extract list of raw job item dictionaries from API response payload."""
        if not raw_data:
            return []

        if isinstance(raw_data, dict):
            # API returns { "data": [ ... ], "has_more": true, ... }
            data = raw_data.get("data")
            if isinstance(data, list):
                return [item for item in data if isinstance(item, dict)]
            # If dict itself represents a single job
            if "id" in raw_data and "title" in raw_data:
                return [raw_data]
            return []

        if isinstance(raw_data, list):
            return [item for item in raw_data if isinstance(item, dict)]

        return []

    def normalize(self, raw_item: dict):
        """Normalize raw item via canonical normalizer."""
        from app.ingestion.normalizer import normalize_job_opportunities_api_item
        return normalize_job_opportunities_api_item(raw_item, self.source_id)

