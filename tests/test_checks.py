"""Synthetic fixtures and a fake language model: tests the code, not the results."""
import json
import joblib
import numpy as np
import pandas as pd
import pytest
from ml.synthetic import build
from ml.llm_baseline import evaluate
from ml.plantest import plan_test

@pytest.fixture(scope="module")
def data(tmp_path_factory):
    folder = tmp_path_factory.mktemp("data")
    build(folder)
    return (pd.read_csv(folder / "processed" / "posts.csv"),
            joblib.load(folder / "model" / "intel.joblib"))

def test_plan_test_respects_budget_and_cutoff(data):
    posts, model = data
    ids = posts.creator.unique()
    before = pd.DataFrame({"creator": ids, "date": "2017-01-01",
                           "subs": np.arange(len(ids)) * 1000 + 10000})
    rows, summary = plan_test(posts, model, before)
    assert (rows.spent <= 1_000_000).all() and len(summary) == 4
    assert rows.pool_rule.nunique() == 2
    future = before.assign(date="2030-01-01", subs=before.subs[::-1].to_numpy())
    pd.testing.assert_frame_equal(rows, plan_test(posts, model, pd.concat([before, future]))[0])

def test_language_model_baseline(data):
    def fake(prompt):
        facts = json.loads(prompt[prompt.index("\n[") + 1:])
        return json.dumps([f["usual_views"] for f in facts])
    report, guesses = evaluate(*data, fake, n=40)
    assert report["posts"] == len(guesses) == 40 and report["skipped"] == 0

def test_bad_language_model_reply_is_rejected(data):
    with pytest.raises(ValueError):
        evaluate(*data, lambda prompt: "no idea", n=10)
