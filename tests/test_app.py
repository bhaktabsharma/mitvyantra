from fastapi.testclient import TestClient
from app import server
from app.copilot import inr, money, parse
from app.demo import build

def test_money_and_words():
    assert money("we have ₹10 lakh") == 1_000_000
    assert money("Cut the budget to ₹6,00,000") == 600_000
    assert money("why not C012?") is None
    assert inr(1_000_000) == "₹10,00,000"
    assert "makeup" not in parse("sunscreen, avoid makeup")["topics"]

def test_goal_to_approved_plan(tmp_path, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    build(tmp_path)
    monkeypatch.setattr(server, "DATA", tmp_path)
    server.load.cache_clear(); server.cached.cache_clear()
    web = TestClient(server.app)
    state = {}
    def say(text):
        nonlocal state
        r = web.post("/api/chat", json={"message": text, "state": state}).json()
        state = r["state"]
        return r
    assert "budget" in say("sunscreen launch")["reply"]
    first = say("₹10 lakh")["plan"]
    assert first["picks"] and first["spent"] <= 1_000_000
    who = first["picks"][0]["creator"]
    assert "is in the plan" in say(f"why {who}?")["reply"]
    assert who not in {p["creator"] for p in say(f"remove {who}")["plan"]["picks"]}
    assert say("Cut the budget to ₹6,00,000")["plan"]["spent"] <= 600_000
    assert web.post("/api/approve", json=state).json()["file"].endswith(".json")
    server.load.cache_clear(); server.cached.cache_clear()
