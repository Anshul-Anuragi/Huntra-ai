import html
import logging
import re
from datetime import datetime, timezone
from typing import Any, List, Optional
from urllib.parse import urlparse
from uuid import UUID
import httpx

from app.ingestion.base import BaseSourceAdapter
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


def extract_lever_company_id(base_url: str) -> str:
    """
    Extract the company slug/identifier from a given Lever URL or string.
    Supports:
      - 'https://api.lever.co/v0/postings/fampay?mode=json' -> 'fampay'
      - 'https://api.lever.co/v0/postings/fampay' -> 'fampay'
      - 'https://jobs.lever.co/fampay' -> 'fampay'
      - 'fampay' -> 'fampay'
    """
    raw = (base_url or "").strip().rstrip("/")
    if not raw:
        return "default"

    parsed = urlparse(raw)
    path = parsed.path.strip("/")
    parts = [p for p in path.split("/") if p]

    if "postings" in parts:
        idx = parts.index("postings")
        if idx + 1 < len(parts):
            return parts[idx + 1]

    if "lever.co" in parsed.netloc and len(parts) >= 1:
        return parts[0]

    if len(parts) == 1 and parts[0] not in ("v0", "api"):
        return parts[0]

    return raw.split("/")[-1] or "default"


class LeverAdapter(BaseSourceAdapter):
    """
    Reusable source adapter for Lever ATS official Postings API.
    (https://api.lever.co/v0/postings/{company}?mode=json)
    Can ingest any company hosted on Lever simply by providing its company slug or URL.
    """

    API_BASE = "https://api.lever.co/v0/postings"

    def __init__(
        self,
        source_id: UUID,
        base_url: str,
        timeout: float = 15.0,
    ):
        super().__init__(source_id, base_url)
        self.timeout = timeout
        self.company_id = extract_lever_company_id(base_url)

    async def fetch(self) -> Any:
        """Fetch open postings from Lever public API."""
        endpoint = f"{self.API_BASE}/{self.company_id}?mode=json"
        headers = {
            "User-Agent": "OpportunityRadar/1.0 (Lever Ingestion Engine)",
            "Accept": "application/json",
        }

        logger.info(f"Fetching Lever company '{self.company_id}': {endpoint}")
        try:
            async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
                response = await client.get(endpoint, headers=headers)
                response.raise_for_status()
                return response.json()
        except httpx.HTTPStatusError as exc:
            logger.error(f"Lever API returned HTTP {exc.response.status_code} for '{self.company_id}': {exc}")
            raise RuntimeError(f"HTTP {exc.response.status_code} from Lever for company '{self.company_id}'") from exc
        except httpx.RequestError as exc:
            logger.error(f"Network error connecting to Lever for '{self.company_id}': {exc}")
            raise RuntimeError(f"Network error connecting to Lever: {str(exc)}") from exc
        except Exception as exc:
            logger.error(f"Unexpected error fetching Lever company '{self.company_id}': {exc}")
            raise RuntimeError(f"Unexpected error fetching Lever company: {str(exc)}") from exc

    def parse(self, raw_data: Any) -> List[dict]:
        """Extract posting records from Lever response."""
        if not raw_data:
            return []

        if isinstance(raw_data, list):
            return [p for p in raw_data if isinstance(p, dict) and p.get("id") and p.get("text")]

        if isinstance(raw_data, dict):
            items = raw_data.get("postings") or raw_data.get("data")
            if isinstance(items, list):
                return [p for p in items if isinstance(p, dict) and p.get("id") and p.get("text")]

        return []

    def normalize(self, raw_item: dict) -> OpportunityCreate:
        """
        Normalize a Lever posting into the Canonical OpportunityCreate model.
        """
        if not isinstance(raw_item, dict):
            raise ValueError("Item must be a dictionary")

        raw_id = raw_item.get("id")
        if not raw_id:
            raise ValueError("Lever item missing required 'id'")

        external_id = f"lever-{self.company_id}-{raw_id}"
        title = str(raw_item.get("text") or "Career Opportunity").strip()
        company = self.company_id.replace("-", " ").replace("_", " ").title()

        # URL
        raw_url = raw_item.get("hostedUrl") or raw_item.get("applyUrl") or f"https://jobs.lever.co/{self.company_id}/{raw_id}"
        cleaned_url = normalize_url(str(raw_url))

        # Categories
        categories = raw_item.get("categories") or {}
        location_val = categories.get("location") or ""
        team_val = categories.get("team") or ""
        commitment_val = categories.get("commitment") or ""

        # Workplace Type / Remote
        workplace_type = str(raw_item.get("workplaceType") or "").lower()
        title_lower = title.lower()
        loc_lower = str(location_val).lower()
        remote = "remote" in workplace_type or "remote" in title_lower or "remote" in loc_lower or "virtual" in loc_lower

        location = str(location_val).strip() if location_val else ("Remote" if remote else None)

        # Description
        desc_plain = raw_item.get("descriptionPlain") or ""
        if not desc_plain and raw_item.get("description"):
            desc_plain = _strip_html(raw_item.get("description"))

        # Append list sections (requirements / responsibilities)
        lists_content = []
        for l_item in raw_item.get("lists", []):
            if isinstance(l_item, dict):
                list_title = l_item.get("text")
                content_html = l_item.get("content")
                cleaned_items = _strip_html(content_html)
                if list_title and cleaned_items:
                    lists_content.append(f"### {list_title}\n{cleaned_items}")

        full_desc_body = desc_plain
        if lists_content:
            full_desc_body += "\n\n" + "\n\n".join(lists_content)

        if not full_desc_body.strip():
            full_desc_body = f"Job listing for {title} at {company} hosted on Lever ATS."

        desc_with_attr = f"[Source: {company} | ATS: Lever]\n\n{full_desc_body.strip()}"

        # Opportunity Type
        if "intern" in title_lower or "intern" in str(commitment_val).lower():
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

        # Dates
        created_at_ms = raw_item.get("createdAt")
        published_at = None
        if created_at_ms:
            try:
                published_at = datetime.fromtimestamp(float(created_at_ms) / 1000.0, tz=timezone.utc).replace(tzinfo=None)
            except (ValueError, TypeError, OSError):
                published_at = None

        # Skills & Tags
        skills = []
        if team_val:
            skills.append(team_val.strip())
        if commitment_val:
            skills.append(commitment_val.strip())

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
            remote=remote,
            experience_level=experience_level,
            application_deadline=None,
            published_at=published_at,
            salary_min=None,
            salary_max=None,
            currency=None,
            status="active",
            skills=skills,
            content_hash=content_hash,
        )
