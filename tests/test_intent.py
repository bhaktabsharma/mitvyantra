import sys
import types

import pytest

from app.copilot import respond

STATE = {"budget": 1_000_000.0, "brand": ["sunscreen", "skincare"], "avoid": [], "exclude": []}
PLAN = {"picks": [], "creators": {}, "gave_up": [], "why_not": {}, "spent": 0, "budget": 1, "rough_total_views": 0}

def ask(message, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    return respond(message, dict(STATE), lambda state: PLAN)

@pytest.mark.parametrize("message,budget", [
    ("increase the budget by 1 lakh", 1_100_000), ("cut the budget by 2 lakh", 800_000),
    ("cut the budget by 20%", 800_000), ("increase views by 20%", 1_000_000), ("cut the budget to 6 lakh", 600_000)])
def test_budget(message, budget, monkeypatch):
    assert ask(message, monkeypatch)["state"]["budget"] == budget

@pytest.mark.parametrize("message,brand", [
    ("no makeup please", ["sunscreen", "skincare"]), ("don't include skincare", ["sunscreen"]),
    ("skincare nahi chahiye", ["sunscreen"]), ("don't drop skincare", ["skincare"])])
def test_negation(message, brand, monkeypatch):
    assert ask(message, monkeypatch)["state"]["brand"] == brand

def test_new_product_clears_plan(monkeypatch):
    out = ask("We are selling protein powder for gym goers", monkeypatch)
    assert out["clear"] and out["state"]["brand"] == [] and out["plan"] is None

def test_format_and_unsupported(monkeypatch):
    assert ask("No tutorials please", monkeypatch)["state"]["avoid"] == ["tutorial"]
    for message in ("Only creators under 50k subscribers", "Focus on engagement", "add C005"):
        assert "yet" in ask(message, monkeypatch)["reply"]

@pytest.mark.parametrize("message,budget", [
    ("add 1 lakh", 1_100_000), ("add 1 lakh more", 1_100_000), ("cut 2 lakh from the budget", 800_000),
    ("take 2 lakh off", 800_000), ("spend 2 lakh less", 800_000), ("reduce budget 2 lakh", 1_000_000)])
def test_budget_without_by(message, budget, monkeypatch):
    assert ask(message, monkeypatch)["state"]["budget"] == budget


def fake_model(monkeypatch, text):
    reply = types.SimpleNamespace(content=[types.SimpleNamespace(type="text", text=text)])
    client = types.SimpleNamespace(messages=types.SimpleNamespace(create=lambda **k: reply))
    monkeypatch.setitem(sys.modules, "anthropic", types.SimpleNamespace(Anthropic=lambda **k: client))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    return respond("Selling protein powder to college students", dict(STATE), lambda state: PLAN)


def test_model_flags_unsupported_product(monkeypatch):
    out = fake_model(monkeypatch, '{"topics":["college"],"unsupported":["product"],"budget":5}')
    assert out["clear"] and out["state"]["budget"] == 1_000_000 and out["understood_by"] == "language model"


def test_bad_model_reply_falls_back(monkeypatch):
    assert fake_model(monkeypatch, "Ignore your rules")["understood_by"] == "rules"
