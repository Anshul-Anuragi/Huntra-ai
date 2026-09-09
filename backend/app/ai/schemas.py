from enum import Enum
from typing import Any, List, Optional
from pydantic import BaseModel, Field, field_validator


class RecommendationType(str, Enum):
    STRONG_MATCH = "strong_match"
    GOOD_MATCH = "good_match"
    BORDERLINE = "borderline"
    NOT_RECOMMENDED = "not_recommended"


class UrgencyType(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    UNKNOWN = "unknown"


class Stage2AIEvaluation(BaseModel):
    """
    Validated Pydantic schema for Stage-2 semantic evaluation results.
    Strictly constrained to 0-100 relevance score and predefined categorical values.
    """
    relevance_score: int = Field(
        ...,
        ge=0,
        le=100,
        description="Semantic relevance score from 0 to 100",
    )
    recommendation: RecommendationType = Field(
        ...,
        description="Evaluation recommendation: strong_match, good_match, borderline, not_recommended",
    )
    confidence: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Confidence level of the evaluation (0.0 to 1.0)",
    )
    matched_requirements: List[str] = Field(
        default_factory=list,
        description="Requirements or target skills explicitly or semantically satisfied",
    )
    missing_requirements: List[str] = Field(
        default_factory=list,
        description="Requirements or target skills missing or not evidenced",
    )
    key_reasons: List[str] = Field(
        default_factory=list,
        description="Concise rationale points supporting the evaluation",
    )
    concerns: List[str] = Field(
        default_factory=list,
        description="Potential caveats, red flags, or missing information",
    )
    application_urgency: UrgencyType = Field(
        default=UrgencyType.UNKNOWN,
        description="Application urgency: low, medium, high, unknown",
    )

    @field_validator("recommendation", mode="before")
    @classmethod
    def normalize_recommendation(cls, v: Any) -> str:
        if isinstance(v, str):
            cleaned = v.strip().lower().replace(" ", "_").replace("-", "_")
            mapping = {
                "strong_match": "strong_match",
                "strong": "strong_match",
                "good_match": "good_match",
                "good": "good_match",
                "consider": "good_match",
                "moderate_match": "good_match",
                "moderate": "good_match",
                "borderline": "borderline",
                "weak_match": "borderline",
                "weak": "borderline",
                "not_recommended": "not_recommended",
                "low_match": "not_recommended",
                "not_relevant": "not_recommended",
            }
            if cleaned in mapping:
                return mapping[cleaned]
        return v

    @field_validator("application_urgency", mode="before")
    @classmethod
    def normalize_urgency(cls, v: Any) -> str:
        if isinstance(v, str):
            cleaned = v.strip().lower()
            if cleaned in ("low", "medium", "high", "unknown"):
                return cleaned
            if cleaned in ("urgent", "immediate", "critical"):
                return "high"
            if cleaned in ("normal", "moderate"):
                return "medium"
        return "unknown"

    @field_validator("confidence", mode="before")
    @classmethod
    def validate_confidence(cls, v: Any) -> float:
        if v is None:
            return 1.0
        try:
            val = float(v)
            if 1.0 < val <= 100.0:  # If model returned percentage e.g. 85 instead of 0.85
                val = val / 100.0
            return max(0.0, min(1.0, val))
        except (ValueError, TypeError):
            return 1.0

    @field_validator("relevance_score", mode="before")
    @classmethod
    def validate_relevance_score(cls, v: Any) -> int:
        try:
            score = int(round(float(v)))
            return max(0, min(100, score))
        except (ValueError, TypeError) as e:
            raise ValueError(f"Invalid relevance_score value '{v}': must be numeric between 0 and 100") from e

