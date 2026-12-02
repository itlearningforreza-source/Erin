"""LLM provider abstraction (OpenAI, Gemini, Groq, ...).

Honest contract:
  * No API key -> :class:`LLMNotConfigured`. We never fabricate completions.
  * Provider HTTP/API errors -> :class:`LLMProviderError`. Surfaced, not hidden.
  * Keys are read from the environment (or passed in); they are never logged,
    echoed, or included in returned objects.
  * Which models are available depends on YOUR account; we do not hard-code or
    invent a model catalog. ``model`` is passed through to the provider.
"""

from erin.ai_intelligence.llm.base import (
    ChatMessage,
    LLMCompletion,
    LLMError,
    LLMNotConfigured,
    LLMProvider,
    LLMProviderError,
    LLMUsage,
)
from erin.ai_intelligence.llm.registry import LLMRegistry, default_registry, get_default_registry
from erin.ai_intelligence.llm.providers import (
    GeminiProvider,
    GroqProvider,
    OpenAIProvider,
)

__all__ = [
    "ChatMessage",
    "LLMCompletion",
    "LLMError",
    "LLMNotConfigured",
    "LLMProvider",
    "LLMProviderError",
    "LLMUsage",
    "LLMRegistry",
    "default_registry", "get_default_registry",
    "GeminiProvider",
    "GroqProvider",
    "OpenAIProvider",
]
