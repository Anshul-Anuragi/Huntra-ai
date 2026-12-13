from typing import Any, Optional

from app.ai.base import BaseAIProvider
from app.ai.schemas import Stage2AIEvaluation
from app.ai.service import AIService


async def evaluate_opportunity_semantic_fit(
    opportunity: Any,
    preferences: Any,
    ai_provider: Optional[BaseAIProvider] = None,
) -> Optional[Stage2AIEvaluation]:
    """
    Execute Stage-2 semantic evaluation via Gemini or configured AI provider.
    Provides complete failure isolation, returning None if evaluation fails.
    """
    return await AIService.evaluate_opportunity(
        opportunity=opportunity,
        preferences=preferences,
        provider=ai_provider,
    )

