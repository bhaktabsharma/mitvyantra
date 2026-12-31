"""Synthetic fixtures for testing code only. Never report these numbers."""
import numpy as np
import pandas as pd
from ml.ingest import process
from ml.train import FEATURES, features, train

def fixture(n=200):
    rng = np.random.default_rng(0)
    days = pd.date_range("2017-01-01", periods=n, freq="4D").astype(str)
    rows = []
    for c in "ABCDE":
        for i, day in enumerate(days):
            title = str(rng.choice(["how to x", "review y", "vlog"]))
            views = int(1000 * np.exp(rng.normal(0, .5) + .8 * ("how to" in title)))
            rows.append({"channel_id": c, "display_id": f"{c}{i}", "upload_date": day,
                         "crawl_date": "2019-11-01", "view_count": views, "duration": 60,
                         "title": title, "tags": "a,b"})
    return pd.DataFrame(rows)

def table(raw):
    return features(process(raw, "s")[0]).set_index("post")

def test_features_ignore_the_future():
    raw = fixture()
    changed = raw.copy()
    changed.loc[changed.display_id == "A199", "view_count"] = 10**9
    cols = FEATURES + ["recent_avg_views"]
    pd.testing.assert_frame_equal(table(raw)[cols], table(changed)[cols])

def test_training_outputs(tmp_path):
    posts = process(fixture(), "s")[0]
    assert (posts.recent_avg_views > 0).all()
    report = train(posts, tmp_path)
    assert 0.65 <= report["coverage_of_80_range"] <= 0.95
    p = pd.read_csv(tmp_path / "test_predictions.csv")
    assert ((p.low_views <= p.pred_views) & (p.pred_views <= p.high_views)).all()
    assert (tmp_path / "intel.joblib").exists()
