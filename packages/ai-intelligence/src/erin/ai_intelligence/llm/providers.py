"""Concrete LLM providers: OpenAI, Gemini, Groq.

All are async HTTP via ``httpx``. Keys come from constructor or environment.
No key -> :class:`LLMNotConfigured`. Errors -> :class:`LLMProviderError`.
No keys are logged or returned.
"""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

from erin.ai_intelligence.llm.base import (
    ChatMessage,
    LLMCompletion,
    LLMNotConfigured,
    LLMProviderError,
    LLMUsage,
)

try:  # httpx is a hard dependency of apps/api; guard for standalone use.
    import httpx
except ImportError:  # pragma: no cover
    httpx = None  # type: ignore


def _require_httpx() -> None:
    if httpx is None:  # pragma: no cover
        raise LLMProviderError("httpx is required for LLM providers")


def _redact(text: str, secret: Optional[str]) -> str:
    if secret and secret in text:
        return text.replace(secret, "***")
    return text


class _BaseHTTPProvider:
    provider_id: str = "base"
    default_model: str = ""
    _key_env: tuple[str, ...] = ()
    _base_url: str = ""

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None, timeout: float = 60.0):
        self._api_key = api_key or self._from_env()
        self._base_url = (base_url or self._base_url).rstrip("/")
        self._timeout = timeout

    def _from_env(self) -> Optional[str]:
        for name in self._key_env:
            val = os.environ.get(name)
            if val:
                return val
        return None

    def is_configured(self) -> bool:
        return bool(self._api_key)

    def _key_or_raise(self) -> str:
        if not self._api_key:
            envs = ", ".join(self._key_env)
            raise LLMNotConfigured(
                f"{self.provider_id} API key not configured; set {envs}. No completion is returned."
            )
        return self._api_key

    async def _post_json(self, url: str, headers: Dict[str, str], body: Dict[str, Any]) -> Dict[str, Any]:
        _require_httpx()
        key = self._api_key
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                resp = await client.post(url, headers=headers, json=body)
        except httpx.HTTPError as exc:  # network error
            raise LLMProviderError(f"{self.provider_id} request failed: {_redact(str(exc), key)}") from exc

        if resp.status_code in (401, 403):
            raise LLMNotConfigured(f"{self.provider_id} rejected credentials (HTTP {resp.status_code}).")
        if resp.status_code == 429:
            raise LLMProviderError(f"{self.provider_id} rate limit (HTTP 429).")
        if resp.status_code >= 400:
            raise LLMProviderError(
                f"{self.provider_id} HTTP {resp.status_code}: {_redact(resp.text[:300], key)}"
            )
        try:
            return resp.json()
        except ValueError as exc:
            raise LLMProviderError(f"{self.provider_id} returned non-JSON response.") from exc


class OpenAIProvider(_BaseHTTPProvider):
    provider_id = "openai"
    default_model = "gpt-4o-mini"
    _key_env = ("OPENAI_API_KEY",)
    _base_url = "https://api.openai.com/v1"

    async def complete(
        self,
        messages: List[ChatMessage],
        model: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: Optional[int] = None,
    ) -> LLMCompletion:
        key = self._key_or_raise()
        body: Dict[str, Any] = {
            "model": model or self.default_model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": temperature,
        }
        if max_tokens is not None:
            body["max_tokens"] = max_tokens
        data = await self._post_json(
            f"{self._base_url}/chat/completions",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            body=body,
        )
        try:
            choice = data["choices"][0]
            text = choice["message"]["content"] or ""
            finish = choice.get("finish_reason")
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMProviderError(f"openai: unexpected response shape: {str(data)[:300]}") from exc
        usage = data.get("usage") or {}
        return LLMCompletion(
            text=text,
            provider=self.provider_id,
            model=data.get("model", body["model"]),
            finish_reason=finish,
            usage=LLMUsage(
                prompt_tokens=usage.get("prompt_tokens"),
                completion_tokens=usage.get("completion_tokens"),
                total_tokens=usage.get("total_tokens"),
            ),
            raw=None,
        )


class GroqProvider(OpenAIProvider):
    """Groq exposes an OpenAI-compatible API."""

    provider_id = "groq"
    default_model = "llama-3.3-70b-versatile"
    _key_env = ("GROQ_API_KEY",)
    _base_url = "https://api.groq.com/openai/v1"

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None, timeout: float = 60.0):
        super().__init__(api_key=api_key, base_url=base_url or self._base_url, timeout=timeout)


class GeminiProvider(_BaseHTTPProvider):
    provider_id = "gemini"
    default_model = "gemini-1.5-flash"
    _key_env = ("GEMINI_API_KEY", "GOOGLE_API_KEY")
    _base_url = "https://generativelanguage.googleapis.com/v1beta"

    async def complete(
        self,
        messages: List[ChatMessage],
        model: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: Optional[int] = None,
    ) -> LLMCompletion:
        key = self._key_or_raise()
        model_name = model or self.default_model
        # Gemini has no native "system" role; fold system into the first user turn.
        system_parts = [m.content for m in messages if m.role == "system"]
        contents = []
        for m in messages:
            if m.role == "system":
                continue
            role = "model" if m.role == "assistant" else "user"
            contents.append({"role": role, "parts": [{"text": m.content}]})
        if system_parts:
            sys_text = "\n".join(system_parts)
            if contents:
                first = contents[0]["parts"][0]["text"]
                contents[0]["parts"][0]["text"] = f"{sys_text}\n\n{first}"
            else:
                contents.append({"role": "user", "parts": [{"text": sys_text}]})

        body: Dict[str, Any] = {
            "contents": contents,
            "generationConfig": {"temperature": temperature},
        }
        if max_tokens is not None:
            body["generationConfig"]["maxOutputTokens"] = max_tokens

        url = f"{self._base_url}/models/{model_name}:generateContent"
        data = await self._post_json(
            url,
            headers={"Content-Type": "application/json", "x-goog-api-key": key},
            body=body,
        )
        try:
            candidate = data["candidates"][0]
            parts = candidate["content"]["parts"]
            text = "".join(p.get("text", "") for p in parts)
            finish = candidate.get("finishReason")
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMProviderError(f"gemini: unexpected response shape: {str(data)[:300]}") from exc
        usage = data.get("usageMetadata") or {}
        return LLMCompletion(
            text=text,
            provider=self.provider_id,
            model=model_name,
            finish_reason=finish,
            usage=LLMUsage(
                prompt_tokens=usage.get("promptTokenCount"),
                completion_tokens=usage.get("candidatesTokenCount"),
                total_tokens=usage.get("totalTokenCount"),
            ),
            raw=None,
        )
