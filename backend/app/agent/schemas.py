from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID
from pydantic import BaseModel, Field


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class CandidateProfileToolResult(BaseModel):
    """Normalized candidate profile and career preferences returned by tool."""
    user_id: UUID
    name: str
    email: str
    target_roles: List[str] = Field(default_factory=list)
    target_skills: List[str] = Field(default_factory=list)
    preferred_locations: List[str] = Field(default_factory=list)
    experience_levels: List[str] = Field(default_factory=list)
    opportunity_types: List[str] = Field(default_factory=list)
    remote_preference: str = "any"
    minimum_match_score: float = 70.0


class OpportunityItemToolResult(BaseModel):
    """Normalized opportunity data returned by search and inspection tools."""
    id: UUID
    title: str
    company: Optional[str] = None
    opportunity_type: str = "job"
    location: Optional[str] = None
    remote: bool = False
    experience_level: Optional[str] = None
    skills: List[str] = Field(default_factory=list)
    url: Optional[str] = None
    application_deadline: Optional[datetime] = None
    source_name: Optional[str] = None
    platform: Optional[str] = None


class DeterministicMatchToolResult(BaseModel):
    """Stage-1 rule-based match breakdown for an opportunity."""
    opportunity_id: UUID
    title: str
    company: Optional[str] = None
    total_score: float
    skills_score: float
    matched_skills: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)
    role_score: float
    location_score: float
    experience_score: float
    type_score: float
    recency_score: float
    stage_2_eligible: bool
    disqualification_reasons: List[str] = Field(default_factory=list)


class OpportunityRecommendationItem(BaseModel):
    """Individual opportunity recommendation enriched with career intelligence."""
    opportunity_id: UUID
    title: str
    company: Optional[str] = None
    opportunity_type: str = "job"
    location: Optional[str] = None
    remote: bool = False
    source_name: Optional[str] = None
    platform: Optional[str] = None
    stage1_score: float
    stage2_relevance: Optional[int] = None
    recommendation: str = "good_match"
    confidence: float = 1.0
    key_strengths: List[str] = Field(default_factory=list)
    growth_areas: List[str] = Field(default_factory=list)
    fit_reasoning: str
    actionable_next_steps: List[str] = Field(default_factory=list)
    url: Optional[str] = None
    application_deadline: Optional[datetime] = None


class AgentQueryRequest(BaseModel):
    """Input request for agent recommendation and intelligence synthesis."""
    user_id: UUID = Field(..., description="ID of the candidate to advise")
    query: Optional[str] = Field(
        default=None,
        description="Optional natural language guidance, specific interest, or question"
    )
    opportunity_id: Optional[UUID] = Field(
        default=None,
        description="Optional specific opportunity to target for deep intelligence analysis"
    )
    limit: int = Field(
        default=5,
        ge=1,
        le=20,
        description="Maximum number of recommendations to return"
    )
    include_stage2_ai: bool = Field(
        default=True,
        description="Whether to run Stage-2 AI semantic evaluation on top qualifying matches"
    )


class AgentRecommendationResponse(BaseModel):
    """Complete structured intelligence response produced by Opportunity Intelligence Agent."""
    user_id: UUID
    user_name: Optional[str] = None
    query: Optional[str] = None
    executive_summary: str
    total_evaluated: int
    recommendations: List[OpportunityRecommendationItem] = Field(default_factory=list)
    skills_gap_analysis: List[str] = Field(default_factory=list)
    strategic_advice: str
    generated_at: datetime = Field(default_factory=_utcnow)
    provider: str = "mock"

