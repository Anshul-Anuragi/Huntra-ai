import logging
from typing import Any, Dict, List, Optional
from uuid import UUID
import httpx

from app.core.config import settings
from app.db.models.opportunity import VALID_OPPORTUNITY_TYPES
from app.ingestion.base import BaseSourceAdapter
from app.ingestion.normalizer import (
    infer_opportunity_type,
    parse_datetime_iso,
)
from app.schemas.opportunity import OpportunityCreate
from app.services.opportunity_service import compute_content_hash, normalize_url

logger = logging.getLogger(__name__)


class BrabbleAdapter(BaseSourceAdapter):
    """
    Source adapter for Brabble API (https://brabble.ai/developers).
    Fetches structured listings for hackathons, coding contests, and case competitions
    across platforms (Unstop, Devfolio, etc.) with rate-limiting and failure isolation.
    """

    DEFAULT_ENDPOINT = "/listings"

    def __init__(
        self,
        source_id: UUID,
        base_url: str = "https://brabble.ai/api",
        api_key: Optional[str] = None,
        timeout: float = 15.0,
    ):
        super().__init__(source_id, base_url)
        self.api_key = api_key or settings.BRABBLE_API_KEY
        self.timeout = timeout

    async def fetch(self) -> Any:
        """Call Brabble listings API with authentication and timeout handling."""
        endpoint = self.DEFAULT_ENDPOINT
        url = self.base_url.rstrip("/")
        if not url.endswith(endpoint):
            url = f"{url}{endpoint}"

        headers = {
            "User-Agent": "OpportunityRadar/0.1.0 (Attribution: Brabble)",
            "Accept": "application/json",
        }
        if self.api_key:
            # Brabble supports x-api-key or Bearer token
            headers["x-api-key"] = self.api_key
            headers["Authorization"] = f"Bearer {self.api_key}"

        logger.info(f"Fetching listings from Brabble: {url}")
        try:
            async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
                response = await client.get(url, headers=headers)
                if response.status_code == 401:
                    logger.warning("Brabble API returned HTTP 401 Unauthorized. Check BRABBLE_API_KEY.")
                    raise RuntimeError("Brabble API authentication failed (HTTP 401)")
                elif response.status_code == 429:
                    logger.warning("Brabble API rate limit reached (HTTP 429).")
                    raise RuntimeError("Brabble API rate limit exceeded (HTTP 429)")
                response.raise_for_status()
                return response.json()
        except httpx.HTTPStatusError as exc:
            logger.error(f"Brabble API returned HTTP error {exc.response.status_code}: {exc}")
            raise RuntimeError(f"HTTP {exc.response.status_code} error from Brabble API") from exc
        except httpx.RequestError as exc:
            logger.error(f"Network error while connecting to Brabble API: {exc}")
            raise RuntimeError(f"Network error connecting to Brabble API: {str(exc)}") from exc
        except Exception as exc:
            logger.error(f"Unexpected error fetching from Brabble API: {exc}")
            raise RuntimeError(f"Unexpected error fetching from Brabble: {str(exc)}") from exc

    def parse(self, raw_data: Any) -> List[dict]:
        """Parse Brabble response payload into a list of listing item dictionaries."""
        if not raw_data:
            return []

        if isinstance(raw_data, dict):
            # API may return { "listings": [...] } or { "data": [...] }
            for key in ("listings", "data", "items", "results"):
                items = raw_data.get(key)
                if isinstance(items, list):
                    return [i for i in items if isinstance(i, dict)]
            if "title" in raw_data or "name" in raw_data:
                return [raw_data]
            return []

        if isinstance(raw_data, list):
            return [i for i in raw_data if isinstance(i, dict)]

        return []

    def normalize(self, raw_item: dict) -> OpportunityCreate:
        """
        Normalize a Brabble listing into the canonical OpportunityCreate schema.
        Preserves source attribution, original registration link, and cleans missing fields.
        """
        if not isinstance(raw_item, dict):
            raise ValueError("Item must be a dictionary")

        external_id = str(raw_item.get("id") or raw_item.get("external_id") or "") or None
        raw_title = raw_item.get("title") or raw_item.get("name") or "Untitled Competition / Hackathon"
        title = str(raw_title).strip()

        organiser = raw_item.get("organiser") or raw_item.get("organizer") or raw_item.get("company")
        platform = raw_item.get("platform")
        
        company = None
        if organiser:
            company = str(organiser).strip()
            if platform and platform.lower() not in company.lower():
                company = f"{company} ({platform})"
        elif platform:
            company = f"{platform} Host"

        # URLs: prioritize original listing URL over shareUrl
        raw_url = raw_item.get("url") or raw_item.get("shareUrl") or raw_item.get("apply_url") or "https://brabble.ai"
        cleaned_url = normalize_url(str(raw_url))

        # Opportunity type mapping
        kind = str(raw_item.get("kind") or raw_item.get("type") or "").lower()
        if "hackathon" in kind or "hack" in title.lower():
            opp_type = "hackathon"
        elif "competition" in kind or "contest" in kind or "challenge" in title.lower():
            opp_type = "competition"
        elif "intern" in kind or "intern" in title.lower():
            opp_type = "internship"
        else:
            inferred = infer_opportunity_type(title, kind)
            opp_type = inferred if inferred in VALID_OPPORTUNITY_TYPES else "competition"

        # Mode and location
        mode = str(raw_item.get("mode") or "").lower()
        remote = mode in ("online", "virtual", "remote", "hybrid") or "online" in title.lower()
        city = raw_item.get("city") or raw_item.get("location")
        location = str(city).strip() if city else ("Online" if remote else None)

        # Dates
        deadline = parse_datetime_iso(raw_item.get("deadline") or raw_item.get("end_date"))
        published_at = parse_datetime_iso(raw_item.get("published_at") or raw_item.get("start_date") or raw_item.get("created_at"))

        # Build comprehensive description preserving attribution and details
        desc_parts = []
        if platform:
            desc_parts.append(f"[Source: Brabble | Platform: {platform}]")
        else:
            desc_parts.append("[Source: Brabble]")

        base_desc = raw_item.get("description")
        if base_desc:
            desc_parts.append(str(base_desc).strip())

        eligibility = raw_item.get("eligibility")
        if eligibility:
            desc_parts.append(f"Eligibility: {eligibility}")

        prize = raw_item.get("prize")
        if prize:
            desc_parts.append(f"Prize: {prize}")

        fee = raw_item.get("fee")
        if fee is not None:
            desc_parts.append(f"Fee: {'Free' if str(fee).lower() in ('0', 'free') else fee}")

        team = raw_item.get("team")
        if team:
            desc_parts.append(f"Team Size: {team}")

        description = "\n\n".join(desc_parts)

        # Skills & tags
        skills: List[str] = []
        raw_skills = raw_item.get("skills") or raw_item.get("tags") or []
        if isinstance(raw_skills, list):
            for s in raw_skills:
                if s and isinstance(s, str) and s.strip() not in skills:
                    skills.append(s.strip())

        if not skills and opp_type == "hackathon":
            skills.extend(["Coding", "Teamwork", "Problem Solving"])

        content_hash = compute_content_hash(title, company, description)

        return OpportunityCreate(
            source_id=self.source_id,
            external_id=external_id,
            title=title,
            company=company,
            description=description,
            url=cleaned_url,
            opportunity_type=opp_type,
            location=location,
            remote=remote,
            experience_level="all_levels" if opp_type in ("hackathon", "competition") else None,
            application_deadline=deadline,
            published_at=published_at,
            salary_min=None,
            salary_max=None,
            currency=None,
            status="active",
            skills=skills,
            content_hash=content_hash,
        )

