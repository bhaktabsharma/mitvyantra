import pandas as pd
import pytest
from fastapi import HTTPException

from app.copilot import respond
from ml.engine import make_plan

STATE = {"budget": 1_000_000.0, "brand": ["skincare"], "avoid": [], "exclude": []}


def creators():
    return pd.DataFrame({"usual": 20000, "pred": [50000] * 5 + [1000], "low": 500, "high": 90000, "fit": 1.0, "growth": 0.0,
                         "avoid": False, "status": "no unusual pattern", "notes": ""}, index=[f"C00{i}" for i in range(1, 7)])


def test_forced_creator_is_funded():
    plan = make_plan(creators(), 40000, include=["C006"])
    assert "C006" in [p["creator"] for p in plan["picks"]] and plan["spent"] <= 40000


def test_rules_are_not_relaxed():
    with pytest.raises(ValueError, match="avoid"):
        make_plan(creators().assign(avoid=True), 40000, include=["C006"])
    with pytest.raises(ValueError, match="no active creator"):
        make_plan(creators(), 40000, include=["C099"])


def planner(state):
    include = state.get("include", [])
    if "C009" in include:
        raise HTTPException(422, "There is no active creator C009.")
    card = {"typical_views": 1, "range_80": [0, 2], "usual_views": 1, "price": 5000, "audit": "check"}
    return {"picks": [{"creator": "C005" if include else "C001", "posts": 1, "cost": 5000}], "creators": {"C005": card},
            "why_not": {"C005": "less value"}, "gave_up": [], "spent": 5000, "budget": state["budget"],
            "rough_total_views": 900 if include else 1000}


def test_chat(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    why = respond("Why not C005?", dict(STATE), planner)
    assert "replacing C001" in why["reply"] and "-100" in why["reply"] and why["state"] == STATE
    both = respond("cut the budget by 2 lakh and add C005", dict(STATE), planner)["state"]
    assert both["budget"] == 800_000 and both["include"] == ["C005"]
    bad = respond("add C009", dict(STATE), planner)
    assert "Nothing changed" in bad["reply"] and bad["state"] == STATE


def test_creator_limit():
    plan = make_plan(creators(), 40000, max_creators=2)
    assert len(plan["picks"]) <= 2 and plan["total_range"][0] <= plan["total_range"][1] and plan["picks"][0]["confidence"]


def test_flagged_creator_is_told_why():
    c = creators()
    c.loc["C001", "status"], c.loc["C001", "low"] = "check", 1
    assert "low estimate" in make_plan(c, 80000)["why_not"]["C001"]
