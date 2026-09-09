from abc import ABC, abstractmethod
from typing import Any, Dict

from app.ai.schemas import Stage2AIEvaluation


class BaseAIProvider(ABC):
    """Abstract interface for AI evaluation providers."""

    @abstractmethod
    async def evaluate_match(
        self,
        opportunity_data: Dict[str, Any],
        user_preference_data: Dict[str, Any],
    ) -> Stage2AIEvaluation:
        """
        Perform semantic evaluation and return structured Stage2AIEvaluation.
        Must raise exceptions on network/authentication/schema errors for caller isolation.
        """
        pass

