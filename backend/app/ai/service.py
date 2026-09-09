import logging
from typing import Any, Dict, Optional

from app.ai.base import BaseAIProvider
from app.ai.providers.gemini_provider import GeminiProvider
from app.ai.providers.mock_provider import MockAIProvider
from app.ai.schemas import Stage2AIEvaluation
from app.core.config import settings

logger = logging.getLogger(__name__)


class AIService:
    """
    Stage-2 AI Evaluation orchestration service.
    Handles data sanitization, provider resolution, and fault-tolerant execution.
    """

    @staticmethod
    def get_provider(provider_override: Optional[BaseAIProvider] = None) -> BaseAIProvider:
        """Resolve active AI provider based on configuration or explicit override."""
        if provider_override is not None:
            return provider_override

        provider_name = (settings.AI_PROVIDER or "gemini").lower()
        if provider_name == "gemini":
            return GeminiProvider(
                api_key=settings.GEMINI_API_KEY,
                model=settings.GEMINI_MODEL,
                timeout=settings.AI_TIMEOUT_SECONDS,
            )
        elif provider_name == "mock":
            return MockAIProvider()
        else:
            logger.warning(f"Unknown AI_PROVIDER '{provider_name}'; defaulting to Gemini.")
            return GeminiProvider(
                api_key=settings.GEMINI_API_KEY,
                model=settings.GEMINI_MODEL,
                timeout=settings.AI_TIMEOUT_SECONDS,
            )

    @staticmethod
    def _get_val(obj: Any, key: str, default: Any = None) -> Any:
        """Safely extract field from dict, Pydantic model, or ORM object."""
        if isinstance(obj, dict):
            return obj.get(key, default)
        return getattr(obj, key, default)

    @classmethod
    def sanitize_opportunity(cls, opportunity: Any) -> Dict[str, Any]:
        """Strip internal database identifiers and prepare clean opportunity payload for LLM."""
        skills = []
        raw_skills = cls._get_val(opportunity, "skills", None)
        if raw_skills:
            for s in raw_skills:
                if isinstance(s, str):
                    skills.append(s)
                elif hasattr(s, "skill"):
                    skills.append(s.skill)
                elif isinstance(s, dict) and "skill" in s:
                    skills.append(s["skill"])

        title = cls._get_val(opportunity, "title", "") or ""
        company = cls._get_val(opportunity, "company", None)
        desc = cls._get_val(opportunity, "description", None)
        opp_type = cls._get_val(opportunity, "opportunity_type", "job") or "job"
        loc = cls._get_val(opportunity, "location", None)
        remote = bool(cls._get_val(opportunity, "remote", False))
        exp_lvl = cls._get_val(opportunity, "experience_level", None)
        deadline = cls._get_val(opportunity, "application_deadline", None)
        pub_at = cls._get_val(opportunity, "published_at", None)
        sal_min = cls._get_val(opportunity, "salary_min", None)
        sal_max = cls._get_val(opportunity, "salary_max", None)
        curr = cls._get_val(opportunity, "currency", None)

        return {
            "title": str(title),
            "company": str(company) if company else None,
            "description": str(desc) if desc else None,
            "opportunity_type": str(opp_type),
            "location": str(loc) if loc else None,
            "remote": remote,
            "experience_level": str(exp_lvl) if exp_lvl else None,
            "application_deadline": str(deadline) if deadline else None,
            "published_at": str(pub_at) if pub_at else None,
            "salary_min": float(sal_min) if sal_min is not None else None,
            "salary_max": float(sal_max) if sal_max is not None else None,
            "currency": str(curr) if curr else None,
            "skills": skills,
        }

    @classmethod
    def sanitize_preferences(cls, preferences: Any) -> Dict[str, Any]:
        """Strip user IDs and metadata, preparing clean preference payload for LLM."""
        return {
            "target_roles": cls._get_val(preferences, "target_roles", None),
            "target_skills": cls._get_val(preferences, "target_skills", None),
            "preferred_locations": cls._get_val(preferences, "preferred_locations", None),
            "experience_levels": cls._get_val(preferences, "experience_levels", None),
            "opportunity_types": cls._get_val(preferences, "opportunity_types", None),
            "remote_preference": cls._get_val(preferences, "remote_preference", None),
        }

    @classmethod
    async def evaluate_opportunity(
        cls,
        opportunity: Any,
        preferences: Any,
        provider: Optional[BaseAIProvider] = None,
    ) -> Optional[Stage2AIEvaluation]:
        """
        Execute Stage-2 semantic evaluation with complete failure isolation.
        Returns validated Stage2AIEvaluation on success, or None on failure.
        """
        active_provider = cls.get_provider(provider)
        opp_data = cls.sanitize_opportunity(opportunity)
        pref_data = cls.sanitize_preferences(preferences)

        try:
            return await active_provider.evaluate_match(
                opportunity_data=opp_data,
                user_preference_data=pref_data,
            )
        except Exception as exc:
            opp_title = opp_data.get("title", "Unknown")
            logger.warning(
                f"Stage-2 AI semantic evaluation failed for opportunity '{opp_title}': {exc}. "
                f"Falling back gracefully to Stage-1 score alone."
            )
            return None
