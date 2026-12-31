"""Synthetic fixtures for testing code only. Never use them as results."""
import pandas as pd
from ml.ingest import process

def raw(n=40):
    days = pd.date_range("2018-01-01", periods=n, freq="7D").astype(str)
    return pd.DataFrame([{"channel_id": c, "display_id": f"{c}{i}", "upload_date": day,
                          "crawl_date": "2019-11-01", "view_count": 100 + i,
                          "duration": 60, "title": "t"}
                         for c in ("A", "B") for i, day in enumerate(days)])

def usual(df):
    return process(df, "test-key-16chars")[0].set_index("post").usual_log_views

def test_ids_hidden():
    out, _ = process(raw(), "test-key-16chars")
    assert not {"channel_id", "display_id"} & set(out.columns)

def test_future_views_do_not_change_earlier_history():
    changed = raw()
    changed.loc[changed.display_id == "A39", "view_count"] = 10**9
    pd.testing.assert_series_equal(usual(raw()), usual(changed))

def test_same_day_post_not_used_as_history():
    df = raw()
    df.loc[df.display_id == "A39", "upload_date"] = df.upload_date[38]
    changed = df.copy()
    changed.loc[changed.display_id == "A38", "view_count"] = 10**9
    pd.testing.assert_series_equal(usual(df), usual(changed))

def test_splits_are_chronological():
    out, _ = process(raw(), "test-key-16chars")
    spans = out.groupby("split").upload_date.agg(["min", "max"])
    order = spans.loc[["train", "valid", "calib", "test"]]
    assert all(order["max"].iloc[i] < order["min"].iloc[i + 1] for i in range(3))

def test_too_new_posts_removed():
    df = raw()
    df.loc[0, "upload_date"] = "2019-10-25"
    assert process(df, "test-key-16chars")[1]["too_new"] == 1
