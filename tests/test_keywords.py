import pandas as pd
from fastapi import HTTPException

from app.copilot import parse, respond
from ml.agents import coverage

MESSAGE = "We are selling protein powder for gym goers"
STATE = {"budget": 1_000_000.0, "brand": ["skincare"], "avoid": [], "exclude": []}


def test_keywords_from_product_and_audience():
    assert parse(MESSAGE)["keywords"] == ["protein powder", "protein", "gym"]
    assert parse("We are launching a sunscreen")["keywords"] == []


def test_coverage_counts_creators():
    posts = pd.DataFrame({"creator": list("abcd"), "upload_date": "2019-01-01", "title": ["protein shake"] * 3 + ["lipstick"]})
    assert coverage(posts, pd.Timestamp("2020-01-01"), ["protein"]) == {"protein": 3}


def test_thin_data_clears_old_plan(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

    def planner(state):
        if state["brand"] != ["skincare"]:
            raise HTTPException(422, "Too few posts.")
        return {"picks": [], "creators": {}, "gave_up": [], "why_not": {}, "rough_total_views": 0}

    out = respond(MESSAGE, dict(STATE), planner)
    assert out["clear"] and out["state"]["brand"] == [] and out["plan"] is None
