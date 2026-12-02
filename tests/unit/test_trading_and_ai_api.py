"""Paper trading + AI agent endpoints (auth overridden; no network; no LLM key)."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from erin.api.routers import trading, ai_agents
from erin.api.routers.auth import get_current_user


def _app(router, prefix):
    app = FastAPI()
    app.include_router(router, prefix=prefix)
    app.dependency_overrides[get_current_user] = lambda: {"id": "tester", "username": "t", "is_active": True}
    return TestClient(app)


def test_paper_trading_full_flow():
    c = _app(trading.router, "/api/v1/trading")
    r = c.post("/api/v1/trading/paper/accounts", json={"name": "crypto", "initial_capital": 100000, "symbols": ["BTCUSDT"]})
    assert r.status_code == 201, r.text
    acct = r.json()["account"]
    aid = r.json()["account_id"]
    assert acct["cash"] == 100000 and r.json()["live"] is False

    # push real price
    r = c.post(f"/api/v1/trading/paper/accounts/{aid}/market", json={"symbol": "BTCUSDT", "price": 50000})
    assert r.status_code == 200
    # place market buy
    r = c.post(f"/api/v1/trading/paper/accounts/{aid}/orders", json={"symbol": "BTCUSDT", "side": "BUY", "quantity": 0.1, "order_type": "MARKET"})
    assert r.status_code == 200, r.text
    order = r.json()
    assert order["symbol"] == "BTCUSDT" and order["side"] == "BUY"
    # push next price to trigger fill
    c.post(f"/api/v1/trading/paper/accounts/{aid}/market", json={"symbol": "BTCUSDT", "price": 50000})
    # positions + account reflect simulated fill
    pos = c.get(f"/api/v1/trading/paper/accounts/{aid}/positions").json()
    acct = c.get(f"/api/v1/trading/paper/accounts/{aid}").json()
    assert acct["cash"] < 100000
    assert isinstance(pos["positions"], dict)
    # unknown account
    assert c.get("/api/v1/trading/paper/accounts/nope").status_code == 404


def test_ai_list_agents_includes_buffett():
    c = _app(ai_agents.router, "/api/v1/ai")
    r = c.get("/api/v1/ai/agents")
    assert r.status_code == 200
    ids = [a["id"] for a in r.json()]
    assert "warren-buffett" in ids
    assert any("not investment advice" in a["disclaimer"].lower() or "not affiliated" in a["disclaimer"].lower() for a in r.json())


def test_ai_unknown_agent_404():
    c = _app(ai_agents.router, "/api/v1/ai")
    r = c.post("/api/v1/ai/agents/nope/analyze", json={"query": "x"})
    assert r.status_code == 404


def test_ai_providers_lists_no_keys():
    c = _app(ai_agents.router, "/api/v1/ai")
    r = c.get("/api/v1/ai/providers")
    assert r.status_code == 200
    body = r.json()
    providers = body["providers"]
    assert {"openai", "gemini", "groq"} <= {p["provider_id"] for p in providers}
    # no key material leaked
    assert all("api_key" not in p for p in providers)


def test_ai_analyze_without_key_503():
    c = _app(ai_agents.router, "/api/v1/ai")
    r = c.post(
        "/api/v1/ai/agents/warren-buffett/analyze",
        json={"query": "Is this a moat?", "symbol": "AAPL", "context": "ROIC 30%", "provider": "openai"},
    )
    # Without OPENAI_API_KEY in env, honest 503 — never a fabricated analysis.
    assert r.status_code == 503, r.text


def test_ai_chat_without_key_503():
    c = _app(ai_agents.router, "/api/v1/ai")
    r = c.post("/api/v1/ai/chat", json={"messages": [{"role": "user", "content": "hi"}], "provider": "groq"})
    assert r.status_code == 503
