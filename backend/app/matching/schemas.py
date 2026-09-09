from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel, Field


class MatchScoreBreakdown(BaseModel):
    role_score: float = Field(..., ge=0.0, le=30.0, description="Role match score (0-30)")
    skills_score: float = Field(..., ge=0.0, le=30.0, description="Skills overlap score (0-30)")
    location_score: float = Field(..., ge=0.0, le=15.0, description="Location/remote compatibility score (0-15)")
    experience_score: float = Field(..., ge=0.0, le=10.0, description="Experience level compatibility score (0-10)")
    type_score: float = Field(..., ge=0.0, le=10.0, description="Opportunity type compatibility score (0-10)")
    recency_score: float = Field(..., ge=0.0, le=5.0, description="Recency bonus score (0-5)")


class Stage1RuleMatch(BaseModel):
    total_score: float = Field(..., ge=0.0, le=100.0, description="Combined deterministic match score (0-100)")
    score_breakdown: MatchScoreBreakdown
    matched_skills: List[str] = Field(default_factory=list, description="Target skills present in opportunity")
    missing_skills: List[str] = Field(default_factory=list, description="Target skills not found in opportunity")
    role_match: bool = Field(..., description="Whether role criteria is satisfied")
    location_match: bool = Field(..., description="Whether location criteria is satisfied")
    experience_match: bool = Field(..., description="Whether experience criteria is satisfied")
    type_match: bool = Field(..., description="Whether opportunity type criteria is satisfied")
    reasons: List[str] = Field(default_factory=list, description="Explainable scoring breakdown reasons")
    stage_2_eligible: bool = Field(..., description="Whether total_score >= minimum_match_score")


# Alias for internal use
MatchResult = Stage1RuleMatch


# Import canonical Stage-2 schema
from app.ai.schemas import Stage2AIEvaluation



class OpportunityMatchEvaluation(BaseModel):
    opportunity_id: UUID
    title: str
    company: Optional[str] = None
    stage1_rule_match: Stage1RuleMatch
    stage2_ai_evaluation: Optional[Stage2AIEvaluation] = None
    qualified_for_notification: bool


class UserMatchingResponse(BaseModel):
    user_id: UUID
    evaluated_count: int
    qualified_matches: List[OpportunityMatchEvaluation]

