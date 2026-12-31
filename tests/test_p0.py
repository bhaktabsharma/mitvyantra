"""Regression tests for the audit's first fixes."""
import sys
import types
from pathlib import Path
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from app import server
from app.copilot import money, parse, understand
from ml.agents import audit
from ml.ingest import process
from ml.synthetic import fixture

def test_start_script_runs_modules():
    assert "python ml/" not in Path("start.sh").read_text()

def test_avoid_lists():
    assert parse("avoid alcohol, gambling and also betting")["avoid"] == ["alcohol", "gambling", "betting"]
    assert parse("avoid alcohol and the budget is ₹5 lakh")["avoid"] == ["alcohol"]

def test_avoid_matches_whole_words():
    posts = process(fixture(40).assign(title="better skincare", like_count=10), "test-key-16chars")[0]
    def hits(word):
        return audit(posts, pd.Timestamp("2019-01-01"), ["skincare"], [word]).avoid.sum()
    assert hits("bet") == 0 and hits("Skincare") > 0

def test_litre_is_not_a_budget():
    assert money("our 1 L sunscreen bottle") is None
    assert money("budget 5 lakh for the 1 L bottle") == money("budget 5 L") == 500_000

def test_model_string_is_one_term(monkeypatch):
    reply = types.SimpleNamespace(content=[types.SimpleNamespace(type="text", text='{"avoid":"alcohol"}')])
    client = types.SimpleNamespace(messages=types.SimpleNamespace(create=lambda **k: reply))
    monkeypatch.setitem(sys.modules, "anthropic", types.SimpleNamespace(Anthropic=lambda **k: client))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    assert understand("sunscreen")[0]["avoid"] == ["alcohol"]

def test_wrong_passwords_lock_out(monkeypatch):
    monkeypatch.setenv("APP_PASSWORD", "long-test-password")
    web = TestClient(server.app)
    codes = [web.get("/api/evidence", auth=("judge", str(i))).status_code for i in range(11)]
    assert codes == [401] * 10 + [429]
    assert web.get("/api/evidence", auth=("judge", "long-test-password")).status_code == 429

def test_paid_key_needs_password(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    with pytest.raises(RuntimeError), TestClient(server.app):
        pass
