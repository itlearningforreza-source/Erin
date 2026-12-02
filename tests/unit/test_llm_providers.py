"""LLM provider abstraction: honest not-configured + response parsing (no network)."""

import pytest

from erin.ai_intelligence.llm import (
    ChatMessage,
    GeminiProvider,
    GroqProvider,
    LLMNotConfigured,
    LLMRegistry,
    OpenAIProvider,
    default_registry,
)
from erin.ai_intelligence.investors import BUILTIN_INVESTORS, make_investor_agent


def test_default_registry_has_openai_gemini_groq():
    ids = {p["provider_id"] for p in default_registry().list_providers()}
    assert {"openai", "gemini", "groq"} <= ids


def test_registry_unknown_provider_raises():
    reg = LLMRegistry()
    with pytest.raises(LLMNotConfigured):
        reg.get("nope")


@pytest.mark.asyncio
async def test_openai_not_configured(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    p = OpenAIProvider(api_key=None)
    assert p.is_configured() is False
    with pytest.raises(LLMNotConfigured):
        await p.complete([ChatMessage(role="user", content="hi")])


@pytest.mark.asyncio
async def test_openai_parses_chat_completion(monkeypatch):
    p = OpenAIProvider(api_key="k")

    async def fake_post(url, headers, body):
        assert headers["Authorization"] == "Bearer k"
        assert body["model"] == "gpt-4o-mini"
        return {
            "model": "gpt-4o-mini",
            "choices": [{"message": {"content": "hello"}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 3, "completion_tokens": 1, "total_tokens": 4},
        }

    monkeypatch.setattr(p, "_post_json", fake_post)
    out = await p.complete([ChatMessage(role="user", content="hi")])
    assert out.text == "hello" and out.provider == "openai" and out.usage.total_tokens == 4


@pytest.mark.asyncio
async def test_groq_is_openai_compatible(monkeypatch):
    p = GroqProvider(api_key="k")
    captured = {}

    async def fake_post(url, headers, body):
        captured["url"] = url
        return {"model": "m", "choices": [{"message": {"content": "x"}, "finish_reason": "stop"}], "usage": {}}

    monkeypatch.setattr(p, "_post_json", fake_post)
    await p.complete([ChatMessage(role="user", content="hi")])
    assert "api.groq.com" in captured["url"]


@pytest.mark.asyncio
async def test_gemini_folds_system_and_parses(monkeypatch):
    p = GeminiProvider(api_key="k")
    captured = {}

    async def fake_post(url, headers, body):
        captured["url"] = url
        captured["body"] = body
        captured["headers"] = headers
        return {
            "candidates": [{"content": {"parts": [{"text": "ok"}]}, "finishReason": "STOP"}],
            "usageMetadata": {"promptTokenCount": 5, "candidatesTokenCount": 1, "totalTokenCount": 6},
        }

    monkeypatch.setattr(p, "_post_json", fake_post)
    out = await p.complete(
        [ChatMessage(role="system", content="SYS"), ChatMessage(role="user", content="U")],
        model="gemini-1.5-flash",
    )
    assert out.text == "ok" and out.provider == "gemini"
    # system folded into first user part; no native system role
    contents = captured["body"]["contents"]
    assert all(c["role"] in ("user", "model") for c in contents)
    assert "SYS" in contents[0]["parts"][0]["text"]
    assert captured["headers"]["x-goog-api-key"] == "k"
    assert out.usage.total_tokens == 6


def test_buffett_persona_emulation_honest():
    assert "warren-buffett" in BUILTIN_INVESTORS
    p = BUILTIN_INVESTORS["warren-buffett"]
    assert "not" in p.system_prompt.lower()
    # emulation, not affiliation
    assert "affiliated" in p.system_prompt.lower() or "not the real person" in p.system_prompt.lower()
    assert "not investment advice" in p.system_prompt.lower()


@pytest.mark.asyncio
async def test_investor_agent_analysis_no_fabrication(monkeypatch):
    prov = OpenAIProvider(api_key="k")

    async def fake_complete(messages, model=None, temperature=0.2, max_tokens=None):
        from erin.ai_intelligence.llm import LLMCompletion
        # capture system + user to assert no invented data instruction
        assert any("data not provided" in m.content.lower() for m in messages if m.role == "system")
        assert any("no structured data" in m.content.lower() for m in messages if m.role == "user")
        assert any("Only use numbers" in m.content for m in messages if m.role == "system")
        return LLMCompletion(text="Thesis: ...", provider="openai", model="gpt-4o-mini")

    monkeypatch.setattr(prov, "complete", fake_complete)
    from erin.ai_intelligence.investors import InvestorAgent
    agent = InvestorAgent(BUILTIN_INVESTORS["warren-buffett"], prov)
    res = await agent.analyze("evaluate", symbol="AAPL", context=None)
    assert res.agent_id == "warren-buffett" and res.analysis == "Thesis: ..."
    assert "not investment advice" in res.disclaimer.lower()
