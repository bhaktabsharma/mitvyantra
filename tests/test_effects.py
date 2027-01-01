import pandas as pd

from ml.panel import effect


def test_effect_lists_changed_creators_only():
    c = pd.DataFrame({"pred": [100, 200, 300]}, index=["C001", "C002", "C003"])
    plan, other = ({"picks": [{"creator": k, "posts": 1} for k in picks]} for picks in (("C001", "C002"), ("C001", "C003")))
    out = effect("Campaign Auditor", "the audit flags", c, plan, other)
    assert [x["creator"] for x in out["changed"]] == ["C002", "C003"] and out["views"] == -100
