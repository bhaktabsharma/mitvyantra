"""Synthetic fixtures for testing code only."""
import json
import joblib
import pandas as pd
from ml.agents import audit
from ml.engine import make_plan, run
from ml.ingest import process
from ml.train import train
from ml.synthetic import fixture

def candidates():
    pred = [30000, 28000, 26000, 24000, 22000, 90000]
    return pd.DataFrame({"usual": 20000, "pred": pred, "low": [20000] * 5 + [10000],
                         "high": 100000, "status": ["no unusual pattern"] * 5 + ["check"],
                         "notes": "", "fit": 1.0, "avoid": 0, "growth": 0.0},
                        index=list("ABCDEF"))

def chosen(plan):
    return {p["creator"] for p in plan["picks"]}

def test_budget_is_never_exceeded():
    for budget in (30_000, 100_000, 600_000, 1_000_000):
        assert make_plan(candidates(), budget)["spent"] <= budget

def test_doubtful_numbers_do_not_win_on_a_high_prediction():
    assert "F" not in chosen(make_plan(candidates(), 100_000))

def test_plan_changes_when_predictions_change():
    c = candidates()
    assert "E" not in chosen(make_plan(c, 80_000))
    c.loc["E", "pred"] = 50000
    assert "E" in chosen(make_plan(c, 80_000))

def test_avoided_terms_exclude_a_creator():
    c = candidates()
    c.loc["A", "avoid"] = 1
    plan = make_plan(c, 100_000)
    assert "A" not in chosen(plan) and plan["why_not"]["A"] == "uses a term to avoid"

def test_end_to_end(tmp_path):
    raw = fixture()
    raw["title"] += " skincare"
    raw["like_count"] = raw.view_count // 25
    posts = process(raw, "test-key-16chars")[0]
    train(posts, tmp_path)
    plan = run(posts, joblib.load(tmp_path / "intel.joblib"))
    assert plan["picks"] and plan["spent"] <= plan["budget"] and plan["trends"]
    json.dumps(plan)

def test_auditor_passes_ordinary_data_and_flags_an_outlier():
    raw = fixture()
    raw["like_count"] = raw.view_count * (raw.channel_id.map(
        {"A": 40, "B": 41, "C": 42, "D": 43, "E": 400})) // 1000
    posts = process(raw, "test-key-16chars")[0]
    result = audit(posts, pd.Timestamp("2019-01-01"), ["skincare"])
    assert (result.status == "check").sum() == 1
    assert (result.status == "no unusual pattern").sum() == 4

def test_tiny_budget_buys_nothing():
    plan = make_plan(candidates(), 1000)
    assert plan["picks"] == [] and plan["spent"] == 0
