from abc import ABC, abstractmethod
from typing import Any, List
from uuid import UUID

from app.schemas.opportunity import OpportunityCreate


class BaseSourceAdapter(ABC):
    """Abstract base class for all external opportunity source adapters."""

    def __init__(self, source_id: UUID, base_url: str):
        self.source_id = source_id
        self.base_url = base_url.rstrip("/")

    @abstractmethod
    async def fetch(self) -> Any:
        """Fetch raw payload from the external source."""
        pass

    @abstractmethod
    def parse(self, raw_data: Any) -> List[dict]:
        """Parse raw response payload into a list of raw listing dictionaries."""
        pass

    @abstractmethod
    def normalize(self, raw_item: dict) -> OpportunityCreate:
        """Normalize a raw listing item into the Canonical OpportunityCreate model."""
        pass

    async def run(self) -> List[dict]:
        """Execute the fetch and parse pipeline, returning raw listing items."""
        raw_payload = await self.fetch()
        return self.parse(raw_payload)

