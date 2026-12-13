import logging
from typing import Dict, Type
from app.db.models.source import Source
from app.ingestion.adapters.brabble import BrabbleAdapter
from app.ingestion.adapters.greenhouse import GreenhouseAdapter
from app.ingestion.adapters.hack_club import HackClubAdapter
from app.ingestion.adapters.job_opportunities_api import JobOpportunitiesApiAdapter
from app.ingestion.adapters.lever import LeverAdapter
from app.ingestion.adapters.remoteok import RemoteOKAdapter
from app.ingestion.adapters.remotive import RemotiveAdapter
from app.ingestion.adapters.theirstack import TheirStackAdapter
from app.ingestion.base import BaseSourceAdapter

logger = logging.getLogger(__name__)

ADAPTER_REGISTRY: Dict[str, Type[BaseSourceAdapter]] = {
    "job_opportunities_api": JobOpportunitiesApiAdapter,
    "brabble": BrabbleAdapter,
    "hack_club": HackClubAdapter,
    "theirstack": TheirStackAdapter,
    "remoteok": RemoteOKAdapter,
    "remotive": RemotiveAdapter,
    "greenhouse": GreenhouseAdapter,
    "lever": LeverAdapter,
}


def resolve_adapter(source: Source) -> BaseSourceAdapter:
    """
    Dynamically resolve and instantiate the appropriate adapter for a Source.
    Inspects source name and base URL to match against registered adapters,
    defaulting gracefully to JobOpportunitiesApiAdapter for standard job feeds.
    """
    name_lower = (source.name or "").lower()
    url_lower = (source.base_url or "").lower()

    if "remoteok" in name_lower or "remoteok.com" in url_lower:
        logger.info(f"Resolved RemoteOKAdapter for source '{source.name}'")
        return RemoteOKAdapter(source_id=source.id, base_url=source.base_url)

    if "remotive" in name_lower or "remotive.com" in url_lower:
        logger.info(f"Resolved RemotiveAdapter for source '{source.name}'")
        return RemotiveAdapter(source_id=source.id, base_url=source.base_url)

    if "greenhouse" in name_lower or "greenhouse.io" in url_lower:
        logger.info(f"Resolved GreenhouseAdapter for source '{source.name}'")
        return GreenhouseAdapter(source_id=source.id, base_url=source.base_url)

    if "lever" in name_lower or "lever.co" in url_lower:
        logger.info(f"Resolved LeverAdapter for source '{source.name}'")
        return LeverAdapter(source_id=source.id, base_url=source.base_url)

    if "brabble" in name_lower or "brabble" in url_lower:
        logger.info(f"Resolved BrabbleAdapter for source '{source.name}'")
        return BrabbleAdapter(source_id=source.id, base_url=source.base_url)

    if "hackclub" in name_lower or "hack_club" in name_lower or "hackclub" in url_lower or "events.hackclub" in url_lower:
        logger.info(f"Resolved HackClubAdapter for source '{source.name}'")
        return HackClubAdapter(source_id=source.id, base_url=source.base_url)

    if "theirstack" in name_lower or "theirstack" in url_lower:
        logger.info(f"Resolved TheirStackAdapter for source '{source.name}'")
        return TheirStackAdapter(source_id=source.id, base_url=source.base_url)

    # Default fallback adapter
    logger.info(f"Resolved JobOpportunitiesApiAdapter for source '{source.name}'")
    return JobOpportunitiesApiAdapter(source_id=source.id, base_url=source.base_url)

