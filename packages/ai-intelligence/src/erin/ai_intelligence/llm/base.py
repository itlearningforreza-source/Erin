"""Core types for the LLM provider abstraction."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Protocol, runtime_checkable


class LLMError(RuntimeError):
    """Base class for LLM errors."""


class LLMNotConfigured(LLMError):
    """Raised when no API key / provider configuration is available."""


class LLMProviderError(LLMError):
    """Raised when the provider returns an error or invalid response."""


@dataclass
class ChatMessage:
    role: str  # "system" | "user" | "assistant"
    content: str


@dataclass
class LLMUsage:
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    total_tokens: Optional[int] = None


@dataclass
class LLMCompletion:
    text: str
    provider: str
    model: str
    usage: LLMUsage = field(default_factory=LLMUsage)
    finish_reason: Optional[str] = None
    raw: Optional[Dict[str, Any]] = None


@runtime_checkable
class LLMProvider(Protocol):
    """Provider interface."""

    provider_id: str
    default_model: str

    def is_configured(self) -> bool: ...

    async def complete(
        self,
        messages: List[ChatMessage],
        model: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: Optional[int] = None,
    ) -> LLMCompletion: ...
