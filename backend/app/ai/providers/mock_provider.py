from typing import Any, Dict

from app.ai.base import BaseAIProvider
from app.ai.schemas import RecommendationType, Stage2AIEvaluation, UrgencyType


class MockAIProvider(BaseAIProvider):
    """
    Mock AI Provider for local deterministic testing and automated test execution.
    """

    def __init__(
        self,
        default_score: int = 88,
        default_recommendation: RecommendationType = RecommendationType.STRONG_MATCH,
        should_fail: bool = False,
        failure_exception: Exception = None,
    ):
        self.default_score = default_score
        self.default_recommendation = default_recommendation
        self.should_fail = should_fail
        self.failure_exception = failure_exception or RuntimeError("Mock AI evaluation failure triggered.")

    async def evaluate_match(
        self,
        opportunity_data: Dict[str, Any],
        user_preference_data: Dict[str, Any],
    ) -> Stage2AIEvaluation:
        if self.should_fail:
            raise self.failure_exception

        target_skills = user_preference_data.get("target_skills") or []
        opp_skills = opportunity_data.get("skills") or []
        matched = [s for s in target_skills if s in opp_skills or s.lower() in str(opportunity_data).lower()]
        missing = [s for s in target_skills if s not in matched]

        title = opportunity_data.get("title", "")
        company = opportunity_data.get("company", "the hiring team")

        return Stage2AIEvaluation(
            relevance_score=self.default_score,
            recommendation=self.default_recommendation,
            confidence=0.92,
            matched_requirements=matched if matched else ["Core technical requirements aligned"],
            missing_requirements=missing,
            key_reasons=[
                f"Strong alignment with target role from {company}",
                f"Opportunity title '{title}' closely matches candidate career objectives",
            ],
            concerns=["Specific project details are briefly described"] if not opp_skills else [],
            application_urgency=UrgencyType.HIGH if "intern" in title.lower() else UrgencyType.MEDIUM,
        )

