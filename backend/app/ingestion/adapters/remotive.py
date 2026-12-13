import html
import logging
import re
from decimal import Decimal
from typing import Any, List, Optional
from uuid import UUID
import httpx

from app.ingestion.base import BaseSourceAdapter
from app.ingestion.normalizer import parse_datetime_iso
from app.schemas.opportunity import OpportunityCreate
from app.services.opportunity_service import compute_content_hash, normalize_url

logger = logging.getLogger(__name__)


def _strip_html(raw_html: Optional[str]) -> str:
    if not raw_html:
        return ""
    text = html.unescape(raw_html)
    text = re.sub(r"</?(p|div|br|li|h[1-6])[^>]*>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    return "\n".join(line for line in lines if line).strip()


def _parse_salary_range(salary_str: Optional[str]):
    """Attempt to parse min and max salary from freeform string like '$170k - $200k'."""
    if not salary_str or not isinstance(salary_str, str):
        return None, None, None

    currency = "USD" if "$" in salary_str else ("EUR" if "€" in salary_str else None)
    # Find all numbers with optional 'k' suffix
    matches = re.findall(r"(\d+(?:\.\d+)?)\s*([kK])?", salary_str)
    if not matches:
        return None, None, currency

    values = []
    for num, k in matches:
        try:
            val = float(num)
            if k:
                val *= 1000
            if val > 1000:  # ignore tiny numbers like hourly or percentages
                values.append(Decimal(str(int(val))))
        except (ValueError, TypeError):
            continue

    if len(values) >= 2:
        return min(values[0], values[1]), max(values[0], values[1]), currency
    elif len(values) == 1:
        return values[0], None, currency

    return None, None, currency


class RemotiveAdapter(BaseSourceAdapter):
    """
    Source adapter for Remotive public API (https://remotive.com/api/remote-jobs).
    Ingests curated remote tech, software development, AI, and data roles worldwide.
    """

    DEFAULT_BASE_URL = "https://remotive.com/api/remote-jobs"

    def __init__(
        self,
        source_id: UUID,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 15.0,
        limit: Optional[int] = 50,
    ):
        super().__init__(source_id, base_url)
        self.timeout = timeout
        self.limit = limit

    async def fetch(self) -> Any:
        """Fetch remote jobs from Remotive public API."""
        url = self.base_url.rstrip("/")
        if not url.endswith("/remote-jobs"):
            if url.endswith("/api"):
                url = f"{url}/remote-jobs"
            elif "remotive.com" in url:
                url = "https://remotive.com/api/remote-jobs"

        params = {}
        if self.limit and self.limit > 0:
            params["limit"] = self.limit

        headers = {
            "User-Agent": "OpportunityRadar/1.0 (Ingestion Engine; mailto:contact@opportunityradar.internal)",
            "Accept": "application/json",
        }

        logger.info(f"Fetching listings from Remotive API: {url} (params: {params})")
        try:
            async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
                response = await client.get(url, params=params, headers=headers)
                response.raise_for_status()
                return response.json()
        except httpx.HTTPStatusError as exc:
            logger.error(f"Remotive API returned HTTP {exc.response.status_code}: {exc}")
            raise RuntimeError(f"HTTP {exc.response.status_code} error from Remotive API") from exc
        except httpx.RequestError as exc:
            logger.error(f"Network error connecting to Remotive API: {exc}")
            raise RuntimeError(f"Network error connecting to Remotive: {str(exc)}") from exc
        except Exception as exc:
            logger.error(f"Unexpected error fetching Remotive listings: {exc}")
            raise RuntimeError(f"Unexpected error fetching Remotive listings: {str(exc)}") from exc

    def parse(self, raw_data: Any) -> List[dict]:
        """Extract job listings from Remotive response."""
        if not raw_data:
            return []

        if isinstance(raw_data, dict):
            raw_jobs = raw_data.get("jobs", [])
            if isinstance(raw_jobs, list):
                return [j for j in raw_jobs if isinstance(j, dict) and j.get("id") and j.get("title")]

        if isinstance(raw_data, list):
            return [j for j in raw_data if isinstance(j, dict) and j.get("id") and j.get("title")]

        return []

    def normalize(self, raw_item: dict) -> OpportunityCreate:
        """
        Normalize a Remotive job listing into the Canonical OpportunityCreate model.
        """
        if not isinstance(raw_item, dict):
            raise ValueError("Item must be a dictionary")

        raw_id = raw_item.get("id")
        if not raw_id:
            raise ValueError("Remotive item missing required 'id'")

        external_id = str(raw_id).strip()
        title = str(raw_item.get("title") or "Remote Role").strip()
        company = str(raw_item.get("company_name") or "Remotive Employer").strip()

        # URLs
        raw_url = raw_item.get("url") or f"https://remotive.com/remote-jobs/{external_id}"
        cleaned_url = normalize_url(str(raw_url))

        # Description
        raw_desc = raw_item.get("description") or ""
        clean_desc = _strip_html(raw_desc) or "Remote tech opportunity discovered via Remotive."
        category = raw_item.get("category") or "General Tech"
        desc_with_attr = f"[Source: Remotive | Category: {category}]\n\n{clean_desc}"

        # Opportunity Type
        title_lower = title.lower()
        if "intern" in title_lower:
            opportunity_type = "internship"
        else:
            opportunity_type = "job"

        # Experience Level
        if "senior" in title_lower or "lead" in title_lower or "staff" in title_lower or "principal" in title_lower:
            experience_level = "senior"
        elif "junior" in title_lower or "entry" in title_lower or "associate" in title_lower:
            experience_level = "entry"
        elif "intern" in title_lower:
            experience_level = "intern"
        else:
            experience_level = "mid"

        # Location
        loc_str = raw_item.get("candidate_required_location") or "Remote / Worldwide"
        location = str(loc_str).strip()

        # Dates
        published_at = parse_datetime_iso(raw_item.get("publication_date"))

        # Salary
        salary_min, salary_max, currency = _parse_salary_range(raw_item.get("salary"))

        # Skills
        skills = []
        if category and category != "General Tech":
            skills.append(category)

        raw_tags = raw_item.get("tags") or []
        if isinstance(raw_tags, list):
            for tag in raw_tags:
                if tag and isinstance(tag, str):
                    cleaned_tag = tag.strip().title()
                    if cleaned_tag and cleaned_tag not in skills:
                        skills.append(cleaned_tag)

        content_hash = compute_content_hash(title, company, desc_with_attr)

        return OpportunityCreate(
            source_id=self.source_id,
            external_id=external_id,
            title=title,
            company=company,
            description=desc_with_attr,
            url=cleaned_url,
            opportunity_type=opportunity_type,
            location=location,
            remote=True,
            experience_level=experience_level,
            application_deadline=None,
            published_at=published_at,
            salary_min=salary_min,
            salary_max=salary_max,
            currency=currency,
            status="active",
            skills=skills,
            content_hash=content_hash,
        )

