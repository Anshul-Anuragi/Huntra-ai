import logging
from decimal import Decimal, InvalidOperation
from typing import Any, List, Optional
from uuid import UUID
import httpx

from app.core.config import settings
from app.db.models.opportunity import VALID_OPPORTUNITY_TYPES
from app.ingestion.base import BaseSourceAdapter
from app.ingestion.normalizer import infer_opportunity_type, parse_datetime_iso
from app.schemas.opportunity import OpportunityCreate
from app.services.opportunity_service import compute_content_hash, normalize_url

logger = logging.getLogger(__name__)


class TheirStackAdapter(BaseSourceAdapter):
    """
    Optional source adapter for TheirStack Jobs API (https://api.theirstack.com/v1).
    Strictly quota-conscious: defaults to minimal request limit (5) and degrades
    gracefully if THEIRSTACK_API_KEY is not configured.
    """

    DEFAULT_ENDPOINT = "/jobs/search"

    def __init__(
        self,
        source_id: UUID,
        base_url: str = "https://api.theirstack.com/v1",
        api_key: Optional[str] = None,
        limit: int = 5,
        timeout: float = 15.0,
    ):
        super().__init__(source_id, base_url)
        self.api_key = api_key or settings.THEIRSTACK_API_KEY
        self.limit = limit
        self.timeout = timeout

    async def fetch(self) -> Any:
        """Fetch listings from TheirStack API if API key is provided."""
        if not self.api_key:
            logger.info("TheirStack API key not configured; skipping external fetch gracefully.")
            return {"data": []}

        endpoint = self.DEFAULT_ENDPOINT
        url = self.base_url.rstrip("/")
        if not url.endswith(endpoint):
            url = f"{url}{endpoint}"

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "User-Agent": "OpportunityRadar/0.1.0",
        }

        # Quota-conscious payload: limit to small batch
        payload = {
            "page": 0,
            "limit": self.limit,
            "order_by": [["date_posted", "desc"]],
        }

        logger.info(f"Fetching {self.limit} jobs from TheirStack: {url}")
        try:
            async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
                response = await client.post(url, json=payload, headers=headers)
                if response.status_code in (401, 403):
                    logger.warning(f"TheirStack authentication failed (HTTP {response.status_code}).")
                    return {"data": []}
                elif response.status_code == 429:
                    logger.warning("TheirStack monthly/hourly rate limit reached (HTTP 429).")
                    return {"data": []}
                response.raise_for_status()
                return response.json()
        except httpx.HTTPStatusError as exc:
            logger.error(f"TheirStack API HTTP error {exc.response.status_code}: {exc}")
            return {"data": []}
        except httpx.RequestError as exc:
            logger.error(f"Network error connecting to TheirStack API: {exc}")
            return {"data": []}
        except Exception as exc:
            logger.error(f"Unexpected error fetching from TheirStack: {exc}")
            return {"data": []}

    def parse(self, raw_data: Any) -> List[dict]:
        """Extract job listings from TheirStack response."""
        if not raw_data:
            return []

        if isinstance(raw_data, dict):
            for key in ("data", "jobs", "results"):
                items = raw_data.get(key)
                if isinstance(items, list):
                    return [i for i in items if isinstance(i, dict)]
            if "job_title" in raw_data or "title" in raw_data:
                return [raw_data]

        if isinstance(raw_data, list):
            return [i for i in raw_data if isinstance(i, dict)]

        return []

    def normalize(self, raw_item: dict) -> OpportunityCreate:
        """Normalize a TheirStack job item into canonical OpportunityCreate model."""
        if not isinstance(raw_item, dict):
            raise ValueError("Item must be a dictionary")

        external_id = str(raw_item.get("id") or "") or None
        raw_title = raw_item.get("job_title") or raw_item.get("title") or "Untitled Job Listing"
        title = str(raw_title).strip()

        company = raw_item.get("company_name") or raw_item.get("company")
        if company:
            company = str(company).strip()

        raw_url = raw_item.get("url") or raw_item.get("source_url") or raw_item.get("final_url") or "https://theirstack.com"
        cleaned_url = normalize_url(str(raw_url))

        opp_type = infer_opportunity_type(title)
        if opp_type not in VALID_OPPORTUNITY_TYPES:
            opp_type = "job"

        location = raw_item.get("location") or raw_item.get("country")
        remote = bool(raw_item.get("remote", False)) or "remote" in str(location or "").lower()

        published_at = parse_datetime_iso(raw_item.get("date_posted") or raw_item.get("first_seen"))

        # Description with source attribution
        base_desc = raw_item.get("description") or ""
        desc_with_attr = f"[Source: TheirStack]\n\n{str(base_desc).strip()}" if base_desc else "[Source: TheirStack]"

        # Skills from technologies tag list
        skills: List[str] = []
        technologies = raw_item.get("technologies") or []
        if isinstance(technologies, list):
            for tech in technologies:
                if isinstance(tech, str) and tech.strip() and tech.strip() not in skills:
                    skills.append(tech.strip())
                elif isinstance(tech, dict) and "name" in tech:
                    name = str(tech["name"]).strip()
                    if name and name not in skills:
                        skills.append(name)

        # Salary parsing if present
        salary_min = None
        salary_max = None
        if raw_item.get("min_salary") is not None:
            try:
                salary_min = Decimal(str(raw_item["min_salary"]))
            except InvalidOperation:
                salary_min = None
        if raw_item.get("max_salary") is not None:
            try:
                salary_max = Decimal(str(raw_item["max_salary"]))
            except InvalidOperation:
                salary_max = None

        currency = str(raw_item.get("currency")).upper() if raw_item.get("currency") else None
        content_hash = compute_content_hash(title, company, desc_with_attr)

        return OpportunityCreate(
            source_id=self.source_id,
            external_id=external_id,
            title=title,
            company=company,
            description=desc_with_attr,
            url=cleaned_url,
            opportunity_type=opp_type,
            location=str(location) if location else None,
            remote=remote,
            experience_level=raw_item.get("seniority"),
            application_deadline=None,
            published_at=published_at,
            salary_min=salary_min,
            salary_max=salary_max,
            currency=currency,
            status="active",
            skills=skills,
            content_hash=content_hash,
        )

