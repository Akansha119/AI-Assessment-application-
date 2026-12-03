"""Resolve the configured LLM provider without instantiating it at import time."""
from app.ai.base import AIProviderError, LLMProvider
from app.ai.mock import MockProvider
from app.ai.openai_compatible import OpenAICompatibleProvider
from app.core.config import settings


def get_provider() -> LLMProvider:
    provider = (settings.ai_provider or "mock").strip().lower()
    if provider == "mock":
        return MockProvider()
    if provider in {"openai", "openai_compatible", "azure_openai"}:
        return OpenAICompatibleProvider()
    raise AIProviderError(f"Unsupported AI_PROVIDER: {settings.ai_provider}")
