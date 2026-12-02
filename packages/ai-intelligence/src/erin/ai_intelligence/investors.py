"""AI investor agents that emulate famous investing styles.

Honest contract:
  * These agents produce LLM-generated ANALYSIS ONLY. They are not financial
    advice, not verified, and not affiliated with or endorsed by the real
    investors named. The persona shapes framing, not truthfulness.
  * No LLM configured -> the call raises :class:`LLMNotConfigured`. No canned
    or fabricated analysis is returned.
  * No market data is invented. Callers pass explicit context; the agent is
    instructed to flag missing data rather than assume numbers.
  * Agents never execute trades.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from erin.ai_intelligence.llm import (
    ChatMessage,
    LLMCompletion,
    LLMProvider,
    default_registry,
    LLMRegistry,
)


@dataclass
class InvestorPersona:
    id: str
    name: str
    style: str
    principles: List[str]
    system_prompt: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "style": self.style,
            "principles": self.principles,
            "disclaimer": (
                "AI-generated analysis emulating a public investing style; "
                "not the real person, not affiliated, not investment advice."
            ),
        }


def _base_rules() -> str:
    return (
        "You are an analysis tool emulating a well-known investing STYLE for research. "
        "Rules: (1) Only use numbers/facts explicitly provided in the user's context; "
        "if a needed datum is missing, say 'data not provided' and do not invent it. "
        "(2) Separate what you can verify from inference; label uncertainty. "
        "(3) You are NOT the real person named and NOT affiliated; do not impersonate them speaking. "
        "(4) Output is research, not investment advice; no buy/sell instructions to the user. "
        "(5) Never claim real-time data. "
        "Produce a concise, structured analysis: Thesis, Key Numbers (only from provided data), "
        "Risks, What would change the view, Confidence."
    )


BUFFETT = InvestorPersona(
    id="warren-buffett",
    name="Warren Buffett (style emulation)",
    style="Value / quality / moat / long-term",
    principles=[
        "Circle of competence; only invest in businesses you understand",
        "Durable economic moat and trustworthy management",
        "Focus on owner earnings / free cash flow, not EPS tricks",
        "Buy wonderful companies at fair prices; margin of safety",
        "Long time horizon; ignore short-term noise",
    ],
    system_prompt=(
        "Emulate Warren Buffett's Berkshire-Hathaway research style: emphasize durable moats, "
        "ROE/ROIC, owner earnings/free cash flow, balance-sheet strength, consistent shareholder "
        "returns, understandable business, and margin of safety. Be candid about what you don't know. "
        + _base_rules()
    ),
)

GRAHAM = InvestorPersona(
    id="benjamin-graham",
    name="Benjamin Graham (style emulation)",
    style="Deep value / margin of safety",
    principles=[
        "Buy below intrinsic value with a wide margin of safety",
        "Focus on net-nets, earnings stability, low debt",
        "Mr. Market is there to serve you, not guide you",
    ],
    system_prompt=(
        "Emulate Benjamin Graham's defensive value style: net current asset value, earnings stability "
        "over 5-10 years, low leverage, margin of safety vs intrinsic value, quantitative screens. "
        + _base_rules()
    ),
)

MUNGER = InvestorPersona(
    id="charlie-munger",
    name="Charlie Munger (style emulation)",
    style="Mental models / quality / rationality",
    principles=[
        "Invert; avoid stupidity rather than seek brilliance",
        "High-quality businesses at sensible prices",
        "Avoid incentives misalignment and complexity",
    ],
    system_prompt=(
        "Emulate Charlie Munger's multidisciplinary, quality-first style: mental models, incentives, "
        "simplicity, durability, rationality; highlight what could go wrong. " + _base_rules()
    ),
)

LYNCH = InvestorPersona(
    id="peter-lynch",
    name="Peter Lynch (style emulation)",
    style="Growth at reasonable price / know what you own",
    principles=[
        "Invest in what you know; classify the company",
        "PEG ratio; growth at a reasonable price",
        "Favor tenbaggers in understandable businesses",
    ],
    system_prompt=(
        "Emulate Peter Lynch's GARP style: company classification, PEG, earnings growth vs price, "
        "invest in what you understand. " + _base_rules()
    ),
)

SOROS = InvestorPersona(
    id="george-soros",
    name="George Soros (style emulation)",
    style="Macro / reflexivity",
    principles=[
        "Reflexivity: prices influence fundamentals and vice versa",
        "Asymmetric bets; cut losses quickly",
        "Focus on macro imbalances and regime shifts",
    ],
    system_prompt=(
        "Emulate George Soros's macro/reflexivity style: regime shifts, imbalances, asymmetry, "
        "feedback loops between sentiment and fundamentals. " + _base_rules()
    ),
)

DALIO = InvestorPersona(
    id="ray-dalio",
    name="Ray Dalio (style emulation)",
    style="Macro / All-Weather / principles",
    principles=[
        "Diversify across uncorrelated return streams",
        "Understand the economic machine and debt cycles",
        "Radical transparency; believability-weighted ideas",
    ],
    system_prompt=(
        "Emulate Ray Dalio's macro/All-Weather style: debt cycles, regimes, diversification, "
        "risk parity thinking, believability-weighting. " + _base_rules()
    ),
)

BOGLE = InvestorPersona(
    id="john-bogle",
    name="John Bogle (style emulation)",
    style="Index / low-cost / long-term",
    principles=[
        "You can't beat the market reliably; own the whole market cheaply",
        "Minimize costs and turnover; stay the course",
    ],
    system_prompt=(
        "Emulate John Bogle's index-investing style: broad diversification, low costs, long horizon, "
        "skepticism of active management. " + _base_rules()
    ),
)

WOOD = InvestorPersona(
    id="cathie-wood",
    name="Cathie Wood (style emulation)",
    style="Disruptive innovation / high-growth",
    principles=[
        "Back disruptive innovation with long horizons",
        "Wright's law / cost curves; reinvest",
        "High volatility accepted for asymmetric upside",
    ],
    system_prompt=(
        "Emulate Cathie Wood's disruptive-innovation style: innovation platforms, cost curves, "
        "long-duration growth, concentration in high-conviction names. " + _base_rules()
    ),
)

BUILTIN_INVESTORS: Dict[str, InvestorPersona] = {
    p.id: p for p in [BUFFETT, GRAHAM, MUNGER, LYNCH, SOROS, DALIO, BOGLE, WOOD]
}


@dataclass
class AgentAnalysis:
    agent_id: str
    agent_name: str
    provider: str
    model: str
    symbol: Optional[str]
    analysis: str
    disclaimer: str = (
        "AI-generated research emulating a public investing style; not affiliated with or endorsed "
        "by the named investor; not investment advice; verify all data independently."
    )
    context_used: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "provider": self.provider,
            "model": self.model,
            "symbol": self.symbol,
            "analysis": self.analysis,
            "disclaimer": self.disclaimer,
            "context_used": self.context_used,
        }


class InvestorAgent:
    """An LLM-backed agent that analyzes in a named investor's style."""

    def __init__(self, persona: InvestorPersona, provider: LLMProvider):
        self.persona = persona
        self.provider = provider

    async def analyze(
        self,
        query: str,
        symbol: Optional[str] = None,
        context: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: Optional[int] = None,
    ) -> AgentAnalysis:
        system = self.persona.system_prompt
        user_parts = []
        if symbol:
            user_parts.append(f"Subject symbol/instrument: {symbol}")
        if context:
            user_parts.append("Provided context (the ONLY facts you may use):\n" + context)
        else:
            user_parts.append("No structured data was provided; do not invent numbers.")
        user_parts.append("Task:\n" + query)
        messages = [
            ChatMessage(role="system", content=system),
            ChatMessage(role="user", content="\n\n".join(user_parts)),
        ]
        completion: LLMCompletion = await self.provider.complete(
            messages, model=model, temperature=temperature, max_tokens=max_tokens
        )
        used = []
        if symbol:
            used.append("symbol")
        if context:
            used.append("context")
        return AgentAnalysis(
            agent_id=self.persona.id,
            agent_name=self.persona.name,
            provider=completion.provider,
            model=completion.model,
            symbol=symbol,
            analysis=completion.text,
            context_used=used,
        )


def list_investor_agents() -> List[Dict[str, Any]]:
    return [p.to_dict() for p in BUILTIN_INVESTORS.values()]


def make_investor_agent(
    agent_id: str,
    provider_id: str = "openai",
    registry: Optional[LLMRegistry] = None,
) -> InvestorAgent:
    if agent_id not in BUILTIN_INVESTORS:
        raise ValueError(f"Unknown investor agent '{agent_id}'. Known: {sorted(BUILTIN_INVESTORS)}")
    reg = registry or default_registry()
    provider = reg.get(provider_id)
    return InvestorAgent(persona=BUILTIN_INVESTORS[agent_id], provider=provider)
