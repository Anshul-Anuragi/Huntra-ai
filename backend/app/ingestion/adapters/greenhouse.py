import html
import logging
import re
from typing import Any, List, Optional
from urllib.parse import urlparse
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


def extract_greenhouse_board_token(base_url: str) -> str:
    """
    Extract the board token from a given Greenhouse URL or identifier.
    Supports:
      - 'https://boards-api.greenhouse.io/v1/boards/coinbase/jobs' -> 'coinbase'
      - 'https://boards-api.greenhouse.io/v1/boards/coinbase' -> 'coinbase'
      - 'https://boards.greenhouse.io/coinbase' -> 'coinbase'
      - 'coinbase' -> 'coinbase'
    """
    raw = (base_url or "").strip().rstrip("/")
    if not raw:
        return "default"

    parsed = urlparse(raw)
    path = parsed.path.strip("/")
    parts = [p for p in path.split("/") if p]

    if "boards" in parts:
        idx = parts.index("boards")
        if idx + 1 < len(parts):
            return parts[idx + 1]

    if len(parts) >= 1 and parts[0] not in ("v1", "api"):
        return parts[0]

    return raw.split("/")[-1] or "default"


class GreenhouseAdapter(BaseSourceAdapter):
    """
    Reusable source adapter for Greenhouse ATS official Job Board API.
    (https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs)
    Can ingest any company hosted on Greenhouse simply by providing its board token or URL.
    """

    API_BASE = "https://boards-api.greenhouse.io/v1/boards"

    def __init__(
        self,
        source_id: UUID,
        base_url: str,
        timeout: float = 15.0,
    ):
        super().__init__(source_id, base_url)
        self.timeout = timeout
        self.board_token = extract_greenhouse_board_token(base_url)

    async def fetch(self) -> Any:
        """Fetch open jobs for the configured board from Greenhouse official API."""
        endpoint = f"{self.API_BASE}/{self.board_token}/jobs?content=true"
        headers = {
            "User-Agent": "OpportunityRadar/1.0 (Greenhouse Ingestion Engine)",
            "Accept": "application/json",
        }

        logger.info(f"Fetching Greenhouse board '{self.board_token}': {endpoint}")
        try:
            async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
                response = await client.get(endpoint, headers=headers)
                response.raise_for_status()
                return response.json()
        except httpx.HTTPStatusError as exc:
            logger.error(f"Greenhouse API returned HTTP {exc.response.status_code} for '{self.board_token}': {exc}")
            raise RuntimeError(f"HTTP {exc.response.status_code} from Greenhouse for board '{self.board_token}'") from exc
        except httpx.RequestError as exc:
            logger.error(f"Network error connecting to Greenhouse for '{self.board_token}': {exc}")
            raise RuntimeError(f"Network error connecting to Greenhouse: {str(exc)}") from exc
        except Exception as exc:
            logger.error(f"Unexpected error fetching Greenhouse board '{self.board_token}': {exc}")
            raise RuntimeError(f"Unexpected error fetching Greenhouse board: {str(exc)}") from exc

    def parse(self, raw_data: Any) -> List[dict]:
        """Extract job records from Greenhouse response."""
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
        Normalize a Greenhouse job listing into the Canonical OpportunityCreate model.
        """
        if not isinstance(raw_item, dict):
            raise ValueError("Item must be a dictionary")

        raw_id = raw_item.get("id")
        if not raw_id:
            raise ValueError("Greenhouse item missing required 'id'")

        external_id = f"gh-{self.board_token}-{raw_id}"
        title = str(raw_item.get("title") or "Career Opportunity").strip()

        # Company name
        company = (
            raw_item.get("company_name")
            or self.board_token.replace("-", " ").replace("_", " ").title()
        ).strip()

        # URL
        raw_url = raw_item.get("absolute_url") or f"https://boards.greenhouse.io/{self.board_token}/jobs/{raw_id}"
        cleaned_url = normalize_url(str(raw_url))

        # Location & Remote
        loc_data = raw_item.get("location")
        if isinstance(loc_data, dict):
            location_str = loc_data.get("name") or ""
        elif isinstance(loc_data, str):
            location_str = loc_data
        else:
            location_str = ""

        loc_lower = location_str.lower()
        title_lower = title.lower()
        remote = "remote" in loc_lower or "remote" in title_lower or "anywhere" in loc_lower or "virtual" in loc_lower
        location = location_str.strip() if location_str else ("Remote" if remote else None)

        # Description
        raw_desc = raw_item.get("content") or ""
        clean_desc = _strip_html(raw_desc) or f"Job listing for {title} at {company} hosted on Greenhouse ATS."
        desc_with_attr = f"[Source: {company} | ATS: Greenhouse]\n\n{clean_desc}"

        # Opportunity Type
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

        # Dates
        published_at = parse_datetime_iso(raw_item.get("first_published") or raw_item.get("updated_at"))
        deadline = parse_datetime_iso(raw_item.get("application_deadline"))

        # Skills & Departments
        skills = []
        raw_depts = raw_item.get("departments") or []
        if isinstance(raw_depts, list):
            for d in raw_depts:
                if isinstance(d, dict) and d.get("name"):
                    d_name = d["name"].strip()
                    if d_name and d_name not in skills:
                        skills.append(d_name)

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
            application_deadline=deadline,
            published_at=published_at,
            salary_min=None,
            salary_max=None,
            currency=None,
            status="active",
            skills=skills,
            content_hash=content_hash,
        )

