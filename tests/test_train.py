"""Synthetic fixtures for testing code only. Never report these numbers."""
import pandas as pd
from ml.ingest import process
from ml.synthetic import fixture
from ml.train import FEATURES, features, train

def table(raw):
    return features(process(raw, "test-key-16chars")[0]).set_index("post")

def test_features_ignore_the_future():
    raw = fixture()
    changed = raw.copy()
    changed.loc[changed.display_id == "A199", "view_count"] = 10**9
    cols = FEATURES + ["recent_avg_views"]
    pd.testing.assert_frame_equal(table(raw)[cols], table(changed)[cols])

def test_training_outputs(tmp_path):
    posts = process(fixture(), "test-key-16chars")[0]
    assert (posts.recent_avg_views > 0).all()
    report = train(posts, tmp_path)
    assert 0.65 <= report["coverage_of_80_range"] <= 0.95
    p = pd.read_csv(tmp_path / "test_predictions.csv")
    assert ((p.low_views <= p.pred_views) & (p.pred_views <= p.high_views)).all()
    assert (tmp_path / "intel.joblib").exists()
