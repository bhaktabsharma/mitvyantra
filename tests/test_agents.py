import pandas as pd
from ml.agents import audit, trend_scout
from ml.engine import make_plan
from ml.ingest import process
from ml.panel import CLEAN, panel
from ml.synthetic import fixture
from tests.test_engine import candidates

AS_OF = pd.Timestamp("2019-01-01")

def test_avoid_term_in_an_old_post_still_counts():
    raw = fixture(60)
    raw.loc[raw.display_id == "A10", "title"] = "giveaway"
    assert audit(process(raw, "test-key-16chars")[0], AS_OF, ["skincare"], ["giveaway"]).avoid.sum() == 1

def test_trend_range_uses_later_windows():
    trends = trend_scout(process(fixture(), "test-key-16chars")[0], AS_OF)
    assert trends["skincare"]["held_out_windows"] == 16

def test_conflict_shows_what_the_audit_changed():
    c = candidates().assign(topic="skincare")
    out = panel(c, {}, make_plan(c, 1e5), make_plan(c.assign(status=CLEAN), 1e5), (), 10, [0, 0, 0])
    f = next(x for x in out["resolution"]["conflicts"] if x["creator"] == "F")
    assert f["posts"] == 0 and f["posts_without_flags"] > 0
    assert [a["agent"] for a in out["agents"]] == ["Trend Scout", "Influencer Intel", "Campaign Auditor"]
    assert out["agents"][0]["status"] == "insufficient data"
