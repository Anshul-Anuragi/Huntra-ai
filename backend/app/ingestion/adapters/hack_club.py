import logging
from typing import Any, List, Optional
from uuid import UUID
import httpx

from app.core.config import settings
from app.ingestion.base import BaseSourceAdapter
from app.ingestion.normalizer import parse_datetime_iso
from app.schemas.opportunity import OpportunityCreate
from app.services.opportunity_service import compute_content_hash, normalize_url

logger = logging.getLogger(__name__)


class HackClubAdapter(BaseSourceAdapter):
    """
    Source adapter for official Hack Club Events API (https://hackathons.hackclub.com/api/events/upcoming).
    Fetches structured student hackathons and high-school builder events.
    """

    DEFAULT_ENDPOINT = "/upcoming"

    def __init__(
        self,
        source_id: UUID,
        base_url: str = "https://hackathons.hackclub.com/api/events/upcoming",
        timeout: float = 15.0,
    ):
        super().__init__(source_id, base_url)
        self.timeout = timeout

    async def fetch(self) -> Any:
        """Call official Hack Club Events API."""
        url = self.base_url.rstrip("/")
        # If user passed base /api or /events, append /upcoming if not already present
        if url.endswith("/events"):
            url = f"{url}/upcoming"
        elif url.endswith("/api"):
            url = f"{url}/events/upcoming"

        headers = {
            "User-Agent": "OpportunityRadar/0.1.0 (Hack Club Ingestion)",
            "Accept": "application/json",
        }

        logger.info(f"Fetching events from Hack Club: {url}")
        try:
            async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
                response = await client.get(url, headers=headers)
                response.raise_for_status()
                return response.json()
        except httpx.HTTPStatusError as exc:
            logger.error(f"Hack Club Events API returned HTTP error {exc.response.status_code}: {exc}")
            raise RuntimeError(f"HTTP {exc.response.status_code} error from Hack Club Events API") from exc
        except httpx.RequestError as exc:
            logger.error(f"Network error while connecting to Hack Club Events API: {exc}")
            raise RuntimeError(f"Network error connecting to Hack Club: {str(exc)}") from exc
        except Exception as exc:
            logger.error(f"Unexpected error fetching Hack Club events: {exc}")
            raise RuntimeError(f"Unexpected error fetching Hack Club events: {str(exc)}") from exc

    def parse(self, raw_data: Any) -> List[dict]:
        """Extract event dictionaries from API response."""
        if not raw_data:
            return []

        if isinstance(raw_data, list):
            return [e for e in raw_data if isinstance(e, dict)]

        if isinstance(raw_data, dict):
            for key in ("events", "data", "items"):
                items = raw_data.get(key)
                if isinstance(items, list):
                    return [e for e in items if isinstance(e, dict)]
            if "name" in raw_data or "title" in raw_data:
                return [raw_data]

        return []

    def normalize(self, raw_item: dict) -> OpportunityCreate:
        """
        Normalize a Hack Club event into the canonical OpportunityCreate schema.
        Maps high school and college hackathons into standard hackathon opportunity.
        """
        if not isinstance(raw_item, dict):
            raise ValueError("Item must be a dictionary")

        external_id = str(raw_item.get("id") or "") or None
        raw_title = raw_item.get("name") or raw_item.get("title") or "Hack Club Hackathon"
        title = str(raw_title).strip()

        # Company / Organizer
        organizer = raw_item.get("organizer") or raw_item.get("club") or "Hack Club Community"
        company = f"{organizer} (Hack Club)" if "hack club" not in str(organizer).lower() else str(organizer)

        # URLs
        raw_url = raw_item.get("website") or raw_item.get("url") or raw_item.get("apply_url") or "https://events.hackclub.com"
        cleaned_url = normalize_url(str(raw_url))

        # Location & Remote
        is_virtual = bool(raw_item.get("virtual") or raw_item.get("remote", False))
        loc_str = raw_item.get("location") or raw_item.get("city")
        if not loc_str and is_virtual:
            location = "Virtual / Online"
            remote = True
        elif is_virtual:
            location = str(loc_str)
            remote = True
        else:
            location = str(loc_str) if loc_str else None
            remote = "online" in str(location or "").lower()

        # Dates
        deadline = parse_datetime_iso(raw_item.get("end") or raw_item.get("end_date") or raw_item.get("deadline"))
        published_at = parse_datetime_iso(raw_item.get("start") or raw_item.get("start_date") or raw_item.get("created_at"))

        # Description
        desc_text = raw_item.get("description") or "Student hackathon organized through the Hack Club network."
        desc_with_attr = f"[Source: Hack Club Events]\n\n{desc_text.strip()}"

        skills = ["Hackathon", "Coding", "Open Source", "Team Collaboration"]
        raw_skills = raw_item.get("skills") or raw_item.get("tags") or []
        if isinstance(raw_skills, list):
            for s in raw_skills:
                if s and isinstance(s, str) and s.strip() not in skills:
                    skills.append(s.strip())

        content_hash = compute_content_hash(title, company, desc_with_attr)

        return OpportunityCreate(
            source_id=self.source_id,
            external_id=external_id,
            title=title,
            company=company,
            description=desc_with_attr,
            url=cleaned_url,
            opportunity_type="hackathon",
            location=location,
            remote=remote,
            experience_level="beginner_friendly",
            application_deadline=deadline,
            published_at=published_at,
            salary_min=None,
            salary_max=None,
            currency=None,
            status="active",
            skills=skills,
            content_hash=content_hash,
        )
