from fastapi.testclient import TestClient
from app import server
from app.copilot import inr, money, parse, respond
from ml.synthetic import build

def test_money_and_words():
    assert money("we have ₹10 lakh") == 1_000_000
    assert money("Cut the budget to ₹6,00,000") == 600_000
    assert money("why not C012?") is None
    assert inr(1_000_000) == "₹10,00,000"
    assert "makeup" not in parse("sunscreen, avoid makeup")["topics"]
    assert money("Cut the budget to 600000") == 600_000
    assert money("creators under 50k followers") is None
    assert money("at least 1 lakh subscribers") is None
    assert parse("avoid creators who promote alcohol")["avoid"] == ["alcohol"]

def test_goal_to_approved_plan(tmp_path, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    build(tmp_path)
    monkeypatch.setattr(server, "DATA", tmp_path)
    server.load.cache_clear()
    server.cached.cache_clear()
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
    built = web.post("/api/plan", json=state).json()
    assert built["spent"] <= 1_000_000 and len(built["creators"]) >= len(built["picks"])
    assert web.post("/api/plan", json={}).status_code == 422
    assert "most value per rupee" in say("Why this plan?")["reply"]
    who = first["picks"][0]["creator"]
    assert "is in the plan" in say(f"why {who}?")["reply"]
    assert who not in {p["creator"] for p in say(f"remove {who}")["plan"]["picks"]}
    assert say("Cut the budget to ₹6,00,000")["plan"]["spent"] <= 600_000
    assert web.post("/api/approve", json=state).json()["saved"] is False
    assert not (tmp_path / "approved").exists()
    monkeypatch.setenv("SAVE_APPROVALS", "1")
    assert web.post("/api/approve", json=state).json()["file"].endswith(".json")
    server.load.cache_clear()
    server.cached.cache_clear()

def test_absurd_budget_is_refused():
    state = {"budget": None, "brand": [], "avoid": [], "exclude": []}
    out = respond("sunscreen with 999999 crore", state, planner=None)
    assert "at most" in out["reply"] and out["state"]["budget"] is None
