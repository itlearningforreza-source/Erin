"""AI agent API: LLM providers + investor-style research agents.

Honest contract:
  * Requires a configured LLM provider key (OPENAI_API_KEY / GEMINI_API_KEY /
    GROQ_API_KEY). No key -> 503, NOT a fabricated answer.
  * Agents emulate public investing STYLES; not affiliated with/endorsed by the
    named investors; output is research, NOT investment advice; not verified.
  * No market data is invented; pass explicit `context`. Agents never trade.
  * `/api/v1/ai/*` 501 endpoints in `ai.py` remain; these are additive.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from erin.api.routers.auth import get_current_user
from erin.ai_intelligence.llm import (
    ChatMessage,
    LLMError,
    LLMNotConfigured,
    get_default_registry,
)
from erin.ai_intelligence.investors import (
    list_investor_agents,
    make_investor_agent,
    BUILTIN_INVESTORS,
)

router = APIRouter(tags=["ai"])


class ChatRequest(BaseModel):
    messages: List[Dict[str, str]] = Field(..., description="[{role, content}], roles: system|user|assistant")
    provider: str = "openai"
    model: Optional[str] = None
    temperature: float = 0.2
    max_tokens: Optional[int] = None


class AgentAnalyzeRequest(BaseModel):
    query: str = Field(..., description="What to analyze.")
    symbol: Optional[str] = None
    context: Optional[str] = Field(None, description="Only facts the agent may use. No data is invented.")
    provider: str = "openai"
    model: Optional[str] = None
    temperature: float = 0.2
    max_tokens: Optional[int] = None


@router.get("/providers")
async def list_llm_providers(current_user=Depends(get_current_user)) -> Dict[str, Any]:
    """List LLM providers and whether each is configured (key present). No key material returned."""
    reg = get_default_registry()
    return {"providers": reg.list_providers(), "configured": reg.configured_providers()}


@router.get("/agents", response_model=List[Dict[str, Any]])
async def list_agents(current_user=Depends(get_current_user)) -> List[Dict[str, Any]]:
    return list_investor_agents()


@router.get("/agents/{agent_id}")
async def get_agent(agent_id: str, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    if agent_id not in BUILTIN_INVESTORS:
        raise HTTPException(status_code=404, detail=f"Unknown agent '{agent_id}'.")
    return BUILTIN_INVESTORS[agent_id].to_dict()


@router.post("/chat")
async def chat(req: ChatRequest, current_user=Depends(get_current_user)) -> Dict[str, Any]:
    reg = get_default_registry()
    try:
        provider = reg.get(req.provider)
    except LLMNotConfigured as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    messages = [ChatMessage(role=m.get("role", "user"), content=m.get("content", "")) for m in req.messages]
    try:
        completion = await provider.complete(
            messages, model=req.model, temperature=req.temperature, max_tokens=req.max_tokens
        )
    except LLMNotConfigured as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except LLMError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    return {
        "provider": completion.provider,
        "model": completion.model,
        "text": completion.text,
        "finish_reason": completion.finish_reason,
        "usage": {
            "prompt_tokens": completion.usage.prompt_tokens,
            "completion_tokens": completion.usage.completion_tokens,
            "total_tokens": completion.usage.total_tokens,
        },
    }


@router.post("/agents/{agent_id}/analyze")
async def analyze_with_agent(
    agent_id: str, req: AgentAnalyzeRequest, current_user=Depends(get_current_user)
) -> Dict[str, Any]:
    if agent_id not in BUILTIN_INVESTORS:
        raise HTTPException(status_code=404, detail=f"Unknown agent '{agent_id}'.")
    reg = get_default_registry()
    try:
        provider = reg.get(req.provider)
    except LLMNotConfigured as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    agent = make_investor_agent(agent_id, provider_id=req.provider, registry=reg)
    try:
        result = await agent.analyze(
            query=req.query, symbol=req.symbol, context=req.context,
            model=req.model, temperature=req.temperature, max_tokens=req.max_tokens,
        )
    except LLMNotConfigured as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except LLMError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    return result.to_dict()
