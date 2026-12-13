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
    # Replace block level elements with newlines
    text = re.sub(r"</?(p|div|br|li|h[1-6])[^>]*>", "\n", text, flags=re.IGNORECASE)
    # Strip all other HTML tags
    text = re.sub(r"<[^>]+>", " ", text)
    # Collapse excess whitespace
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    return "\n".join(line for line in lines if line).strip()


class RemoteOKAdapter(BaseSourceAdapter):
    """
    Source adapter for RemoteOK public API (https://remoteok.com/api).
    Ingests global remote developer, AI/ML, DevOps, and tech listings.
    """

    DEFAULT_BASE_URL = "https://remoteok.com/api"

    def __init__(
        self,
        source_id: UUID,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 15.0,
    ):
        super().__init__(source_id, base_url)
        self.timeout = timeout

    async def fetch(self) -> Any:
        """Fetch listings from RemoteOK public JSON API."""
        url = self.base_url.rstrip("/")
        if not url.endswith("/api"):
            url = f"{url}/api"

        headers = {
            "User-Agent": "OpportunityRadar/1.0 (Ingestion Engine; mailto:contact@opportunityradar.internal)",
            "Accept": "application/json",
        }

        logger.info(f"Fetching listings from RemoteOK API: {url}")
        try:
            async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
                response = await client.get(url, headers=headers)
                response.raise_for_status()
                return response.json()
        except httpx.HTTPStatusError as exc:
            logger.error(f"RemoteOK API returned HTTP {exc.response.status_code}: {exc}")
            raise RuntimeError(f"HTTP {exc.response.status_code} error from RemoteOK API") from exc
        except httpx.RequestError as exc:
            logger.error(f"Network error connecting to RemoteOK API: {exc}")
            raise RuntimeError(f"Network error connecting to RemoteOK: {str(exc)}") from exc
        except Exception as exc:
            logger.error(f"Unexpected error fetching RemoteOK listings: {exc}")
            raise RuntimeError(f"Unexpected error fetching RemoteOK listings: {str(exc)}") from exc

    def parse(self, raw_data: Any) -> List[dict]:
        """
        Parse raw JSON response.
        RemoteOK includes an informational/legal notice dict as the first element;
        this parser safely ignores non-job metadata and extracts valid job items.
        """
        if not raw_data or not isinstance(raw_data, list):
            return []

        jobs = []
        for item in raw_data:
            if not isinstance(item, dict):
                continue
            # Non-job metadata records lack "id" or "position"
            if not item.get("id") or not item.get("position"):
                continue
            jobs.append(item)

        return jobs

    def normalize(self, raw_item: dict) -> OpportunityCreate:
        """
        Normalize a RemoteOK listing item into the Canonical OpportunityCreate model.
        """
        if not isinstance(raw_item, dict):
            raise ValueError("Item must be a dictionary")

        raw_id = raw_item.get("id")
        if not raw_id:
            raise ValueError("RemoteOK item missing required 'id'")

        external_id = str(raw_id).strip()
        raw_position = raw_item.get("position") or "Remote Tech Role"
        title = str(raw_position).strip()
        company = str(raw_item.get("company") or "Remote Company").strip()

        # Clean URLs
        raw_url = raw_item.get("url") or raw_item.get("apply_url") or f"https://remoteok.com/remote-jobs/{external_id}"
        cleaned_url = normalize_url(str(raw_url))

        # Description
        raw_desc = raw_item.get("description") or ""
        clean_desc = _strip_html(raw_desc) or "Remote opportunity discovered via RemoteOK."
        desc_with_attr = f"[Source: RemoteOK | Platform: RemoteOK]\n\n{clean_desc}"

        # Opportunity Type
        title_lower = title.lower()
        if "intern" in title_lower:
            opportunity_type = "internship"
        else:
            opportunity_type = "job"

        # Experience Level
        words = set(re.findall(r"\b\w+\b", title_lower))
        if "intern" in words or "internship" in words:
            experience_level = "intern"
        elif "senior" in words or "sr" in words or "lead" in words or "staff" in words or "principal" in words:
            experience_level = "senior"
        elif "junior" in words or "jr" in words or "entry" in words or "associate" in words:
            experience_level = "entry"
        else:
            experience_level = "mid"

        # Location
        location = str(raw_item.get("location") or "Remote").strip()

        # Dates
        published_at = parse_datetime_iso(raw_item.get("date"))

        # Compensation
        salary_min = None
        salary_max = None
        currency = None
        raw_min = raw_item.get("salary_min")
        raw_max = raw_item.get("salary_max")
        try:
            if raw_min and float(raw_min) > 0:
                salary_min = Decimal(str(int(raw_min)))
                currency = "USD"
            if raw_max and float(raw_max) > 0:
                salary_max = Decimal(str(int(raw_max)))
                currency = "USD"
        except (ValueError, TypeError):
            pass

        # Skills
        skills = []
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
