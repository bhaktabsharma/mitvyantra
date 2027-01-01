import joblib
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from app import copilot, server
from ml.engine import make_plan, run, scenarios
from ml.ingest import process
from ml.synthetic import build, fixture
from ml.train import check_model, train
from tests.test_engine import candidates

KEY = "test-key-16chars"

def test_ingest_reports_bad_rows():
    raw = fixture(40)
    raw.loc[0, "channel_id"] = " "
    raw.loc[1, "view_count"] = -1
    raw = pd.concat([raw, raw.iloc[[2]].assign(view_count=7)])
    report = process(raw, KEY)[1]
    assert (report["invalid_rows"], report["negative_views"], report["conflicting_duplicates"]) == (1, 1, 1)

def test_short_key_is_refused():
    with pytest.raises(ValueError):
        process(fixture(40), "short")

@pytest.mark.parametrize("budget, change", [(float("nan"), {}), (1e5, {"price": 0.0}),
                                            (1e5, {"pred": float("inf")}), (1e5, {"status": "?"})])
def test_engine_refuses_bad_input(budget, change):
    with pytest.raises(ValueError):
        make_plan(candidates().assign(**change), budget)

def test_plan_states_solver_result():
    assert make_plan(candidates(), 1e5)["solver"] == "optimal"

def test_bad_daily_cap_turns_model_off(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    monkeypatch.setenv("LLM_DAILY_CAP", "lots")
    assert copilot.understand("sunscreen")[1] == "rules"

def test_old_model_is_refused():
    with pytest.raises(ValueError):
        check_model({"point": 0, "low": 0, "high": 0, "margin": 0, "features": []})

def test_health_reports_missing_model(monkeypatch, tmp_path):
    monkeypatch.setattr(server, "DATA", tmp_path)
    server.load.cache_clear()
    assert TestClient(server.app).get("/api/health").json()["model_ready"] is False

def test_main_and_classic_pages_load():
    web = TestClient(server.app)
    assert web.get("/").status_code == web.get("/classic").status_code == 200

def test_demo_data_gives_the_screens_something_to_show(tmp_path):
    build(tmp_path)
    plan = run(pd.read_csv(tmp_path / "processed" / "posts.csv"), joblib.load(tmp_path / "model" / "intel.joblib"),
               budget=1_000_000, brand=["sunscreen"])
    conflicts = plan["resolution"]["conflicts"]
    assert any(c["posts_without_flags"] > c["posts"] for c in conflicts) and len(set(plan["trends"]["sunscreen"]["history"])) > 1

def test_scenarios_keep_within_each_budget(tmp_path):
    build(tmp_path)
    out = scenarios(pd.read_csv(tmp_path / "processed" / "posts.csv"), joblib.load(tmp_path / "model" / "intel.joblib"),
                    budget=1_000_000, brand=["sunscreen"])
    assert all(r["spent"] <= r["budget"] for r in out["budgets"] + out["alternatives"])
    assert out["alternatives"][0]["spent"] == out["budgets"][2]["spent"]
    assert TestClient(server.app).post("/api/scenarios", json={}).status_code == 422

def test_diagnostics_count_every_test_post(tmp_path):
    report = train(process(fixture(), KEY)[0], tmp_path)
    assert sum(r["n"] for r in report["calibration"]["by_history"]) == report["rows"]["test"]
    assert sum(report["residuals"]["counts"]) == report["rows"]["test"]

def test_wide_ranges_are_capped():
    picks = make_plan(candidates().assign(abstain=True), 1e5)["picks"]
    assert all(p["posts"] == 1 and p["cost"] <= 15_000 for p in picks) and sum(p["cost"] for p in picks) <= 30_000

def test_unspent_money_is_explained():
    assert "topics" in make_plan(candidates().assign(fit=0.0), 1e5)["unspent_reason"]
    assert "limits" in make_plan(candidates(), 1000)["unspent_reason"]
