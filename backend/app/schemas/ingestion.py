from uuid import UUID
from pydantic import BaseModel, Field


class IngestionSummary(BaseModel):
    source_id: UUID = Field(..., description="UUID of the ingested source")
    source_name: str = Field(..., description="Name of the source platform")
    fetched: int = Field(0, description="Total raw items fetched from external API")
    valid: int = Field(0, description="Total items successfully parsed and validated")
    created: int = Field(0, description="New opportunities inserted into PostgreSQL")
    updated: int = Field(0, description="Existing opportunities updated with new data")
    skipped: int = Field(0, description="Duplicate unchanged opportunities skipped")
    failed: int = Field(0, description="Items failed due to schema or validation errors")
    duration_ms: int = Field(0, description="Total pipeline execution duration in milliseconds")
    message: str = Field(..., description="Human-readable execution outcome summary")

