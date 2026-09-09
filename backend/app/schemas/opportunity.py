from datetime import datetime
from decimal import Decimal
from typing import List, Literal, Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.db.models.opportunity import VALID_OPPORTUNITY_STATUSES, VALID_OPPORTUNITY_TYPES


class OpportunityBase(BaseModel):
    source_id: UUID = Field(..., description="Foreign key to source")
    external_id: Optional[str] = Field(None, max_length=255, description="External identifier on original platform")
    title: str = Field(..., min_length=1, max_length=500, description="Opportunity title")
    company: Optional[str] = Field(None, max_length=255, description="Hiring company or organization")
    description: Optional[str] = Field(None, description="Full description/details")
    url: str = Field(..., min_length=1, description="Application or listing URL")
    opportunity_type: str = Field(
        ...,
        description=f"Opportunity category, one of: {', '.join(VALID_OPPORTUNITY_TYPES)}",
    )
    location: Optional[str] = Field(None, description="Location text (e.g. Bangalore, India)")
    remote: bool = Field(default=False, description="Whether remote/work-from-home is supported")
    experience_level: Optional[str] = Field(None, max_length=50, description="intern, entry, mid, senior, etc.")
    application_deadline: Optional[datetime] = Field(None, description="Application closing timestamp")
    published_at: Optional[datetime] = Field(None, description="Original publication timestamp")
    salary_min: Optional[Decimal] = Field(None, description="Minimum compensation/stipend")
    salary_max: Optional[Decimal] = Field(None, description="Maximum compensation/stipend")
    currency: Optional[str] = Field(None, max_length=10, description="Currency code (e.g. INR, USD)")
    status: str = Field(default="active", description=f"Status, one of: {', '.join(VALID_OPPORTUNITY_STATUSES)}")
    skills: List[str] = Field(default_factory=list, description="List of required or extracted skill tags")

    @field_validator("opportunity_type")
    @classmethod
    def validate_opportunity_type(cls, v: str) -> str:
        if v not in VALID_OPPORTUNITY_TYPES:
            raise ValueError(
                f"Invalid opportunity_type '{v}'. Must be one of: {', '.join(VALID_OPPORTUNITY_TYPES)}"
            )
        return v

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        if v not in VALID_OPPORTUNITY_STATUSES:
            raise ValueError(
                f"Invalid status '{v}'. Must be one of: {', '.join(VALID_OPPORTUNITY_STATUSES)}"
            )
        return v


class OpportunityCreate(OpportunityBase):
    content_hash: Optional[str] = Field(None, max_length=64, description="SHA-256 hash for deduplication")


class OpportunityRead(BaseModel):
    id: UUID
    source_id: UUID
    external_id: Optional[str] = None
    title: str
    company: Optional[str] = None
    description: Optional[str] = None
    url: str
    opportunity_type: str
    location: Optional[str] = None
    remote: bool = False
    experience_level: Optional[str] = None
    application_deadline: Optional[datetime] = None
    published_at: Optional[datetime] = None
    salary_min: Optional[Decimal] = None
    salary_max: Optional[Decimal] = None
    currency: Optional[str] = None
    status: str
    content_hash: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    skills: List[str] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class OpportunityListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: List[OpportunityRead]


class OpportunityIngestResult(BaseModel):
    opportunity: OpportunityRead
    action: Literal["created", "updated", "duplicate"]
    message: str

