import numpy as np
import pandas as pd
import pytest

from ml.results import export
from ml.stats import creator_bootstrap, ranking


def test_bootstrap_of_a_constant_gap():
    creator = np.repeat(list("abc"), 4)
    out = creator_bootstrap(creator, np.full(12, 0.4), np.full(12, 0.5))
    assert out["creators"] == 3 and out["low"] == pytest.approx(-0.1) and out["high"] == pytest.approx(-0.1)


def test_perfect_ranking():
    actual = pd.Series(range(30), index=[f"C{i:03}" for i in range(30)])
    assert ranking({"model": actual}, actual)["model"] == {"spearman": pytest.approx(1.0), "top_hits": 1.0}


def test_export_copies_aggregates_only(tmp_path):
    data = tmp_path / "data"
    (data / "model").mkdir(parents=True)
    (data / "model" / "evaluation.json").write_text("{}")
    (data / "model" / "test_predictions.csv").write_text("creator\n")
    assert export(data, tmp_path / "results") == ["evaluation.json"]
    (data / "DEMO").write_text("")
    with pytest.raises(ValueError, match="synthetic"):
        export(data, tmp_path / "results")
