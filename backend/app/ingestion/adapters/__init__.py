from app.ingestion.adapters.brabble import BrabbleAdapter
from app.ingestion.adapters.greenhouse import GreenhouseAdapter
from app.ingestion.adapters.hack_club import HackClubAdapter
from app.ingestion.adapters.job_opportunities_api import JobOpportunitiesApiAdapter
from app.ingestion.adapters.lever import LeverAdapter
from app.ingestion.adapters.registry import ADAPTER_REGISTRY, resolve_adapter
from app.ingestion.adapters.remoteok import RemoteOKAdapter
from app.ingestion.adapters.remotive import RemotiveAdapter
from app.ingestion.adapters.theirstack import TheirStackAdapter

__all__ = [
    "JobOpportunitiesApiAdapter",
    "BrabbleAdapter",
    "HackClubAdapter",
    "TheirStackAdapter",
    "RemoteOKAdapter",
    "RemotiveAdapter",
    "GreenhouseAdapter",
    "LeverAdapter",
    "resolve_adapter",
    "ADAPTER_REGISTRY",
]
