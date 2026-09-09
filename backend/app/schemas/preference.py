from datetime import datetime
from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class UserPreferenceBase(BaseModel):
    target_roles: Optional[List[str]] = Field(
        default=None,
        description="Target job or role titles (e.g. ['AI Engineer', 'Backend Developer'])",
    )
    target_skills: Optional[List[str]] = Field(
        default=None,
        description="Target skills (e.g. ['Python', 'FastAPI', 'PostgreSQL'])",
    )
    preferred_locations: Optional[List[str]] = Field(
        default=None,
        description="Preferred geographic locations (e.g. ['Bangalore', 'Remote'])",
    )
    experience_levels: Optional[List[str]] = Field(
        default=None,
        description="Desired experience levels (e.g. ['intern', 'entry'])",
    )
    opportunity_types: Optional[List[str]] = Field(
        default=None,
        description="Target opportunity categories (e.g. ['job', 'internship', 'hackathon'])",
    )
    remote_preference: Optional[str] = Field(
        default=None,
        description="'any', 'required', 'no_remote', etc.",
    )
    minimum_match_score: int = Field(
        default=70,
        ge=0,
        le=100,
        description="Minimum score (0-100) required to trigger notifications",
    )


class UserPreferenceCreate(UserPreferenceBase):
    pass


class UserPreferenceUpdate(UserPreferenceBase):
    pass


class UserPreferenceRead(UserPreferenceBase):
    id: UUID
    user_id: UUID
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

