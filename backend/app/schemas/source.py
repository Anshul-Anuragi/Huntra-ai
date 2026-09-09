from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.db.models.source import VALID_SOURCE_TYPES


class SourceBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=150, description="Source display name")
    type: str = Field(..., description=f"Source type, one of: {', '.join(VALID_SOURCE_TYPES)}")
    base_url: str = Field(..., min_length=1, description="Base or API URL for the source")
    active: bool = Field(default=True, description="Whether this source is actively queried")

    @field_validator("type")
    @classmethod
    def validate_type(cls, v: str) -> str:
        if v not in VALID_SOURCE_TYPES:
            raise ValueError(f"Invalid source type '{v}'. Must be one of: {', '.join(VALID_SOURCE_TYPES)}")
        return v


class SourceCreate(SourceBase):
    pass


class SourceUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=150)
    type: Optional[str] = None
    base_url: Optional[str] = Field(None, min_length=1)
    active: Optional[bool] = None

    @field_validator("type")
    @classmethod
    def validate_type(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in VALID_SOURCE_TYPES:
            raise ValueError(f"Invalid source type '{v}'. Must be one of: {', '.join(VALID_SOURCE_TYPES)}")
        return v


class SourceRead(SourceBase):
    id: UUID
    last_checked_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

