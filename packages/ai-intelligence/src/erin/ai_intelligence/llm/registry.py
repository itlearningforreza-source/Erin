"""Registry of available LLM providers."""

from __future__ import annotations

from typing import Dict, List, Optional

from erin.ai_intelligence.llm.base import LLMNotConfigured, LLMProvider
from erin.ai_intelligence.llm.providers import GeminiProvider, GroqProvider, OpenAIProvider


class LLMRegistry:
    def __init__(self) -> None:
        self._providers: Dict[str, LLMProvider] = {}

    def register(self, provider: LLMProvider) -> None:
        self._providers[provider.provider_id] = provider

    def get(self, provider_id: str) -> LLMProvider:
        if provider_id not in self._providers:
            raise LLMNotConfigured(f"Unknown LLM provider '{provider_id}'. Known: {sorted(self._providers)}")
        return self._providers[provider_id]

    def list_providers(self) -> List[Dict[str, object]]:
        out: List[Dict[str, object]] = []
        for pid, p in sorted(self._providers.items()):
            out.append(
                {
                    "provider_id": pid,
                    "default_model": getattr(p, "default_model", None),
                    "configured": bool(p.is_configured()),
                }
            )
        return out

    def configured_providers(self) -> List[str]:
        return [pid for pid, p in self._providers.items() if p.is_configured()]


def default_registry() -> LLMRegistry:
    reg = LLMRegistry()
    reg.register(OpenAIProvider())
    reg.register(GeminiProvider())
    reg.register(GroqProvider())
    return reg


# Process-wide default registry.
_DEFAULT = default_registry()
def get_default_registry() -> LLMRegistry:
    return _DEFAULT
