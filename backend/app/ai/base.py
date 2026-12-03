"""Provider contract shared by mock and hosted LLM backends."""
from abc import ABC, abstractmethod
from typing import List, Optional


class AIProviderError(RuntimeError):
    """Raised when a provider is misconfigured or returns an unusable response."""


class LLMProvider(ABC):
    name: str = "base"
    model: str = "base"

    @abstractmethod
    def generate_questions(
        self,
        *,
        context: str,
        count: int,
        difficulty: str,
        instructions: Optional[str] = None,
    ) -> List[dict]:
        """Return raw question dictionaries grounded in the supplied context."""

    @abstractmethod
    def answer(self, *, system_prompt: str, user_message: str, context: str) -> str:
        """Return a grounded answer for the tutor conversation."""
