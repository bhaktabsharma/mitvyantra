"""Uncertainty and ranking checks: aggregates only, no titles or per-post guesses."""
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd


def creator_bootstrap(creator, model_error, base_error, n=2000, seed=42):
    """95% interval for MAE(model) - MAE(baseline), resampling whole creators. Below zero favours the model."""
    g = pd.DataFrame({"c": creator, "d": model_error - base_error}).groupby("c").d.agg(["sum", "count"])
    draw = np.random.default_rng(seed).integers(0, len(g), (n, len(g)))
    diff = g["sum"].to_numpy()[draw].sum(1) / g["count"].to_numpy()[draw].sum(1)
    low, high = np.quantile(diff, [0.025, 0.975])
    return {"difference": float(g["sum"].sum() / g["count"].sum()), "low": float(low), "high": float(high), "creators": len(g)}


def ranking(scores, actual, k=10):
    """How well each score orders creators: rank correlation and the share of the real top k it finds."""
    top = set(actual.nlargest(k).index)
    return {name: {"spearman": float(s.loc[actual.index].corr(actual, method="spearman")),
                   "top_hits": len(top & set(s.loc[actual.index].nlargest(k).index)) / k} for name, s in scores.items()}


def rank_by_date(posts, model, horizon=60, step=30, k=10):
    from ml.engine import aliases, candidates  # imported here: ml.engine imports ml.train, which imports this file

    posts = posts.assign(upload_date=pd.to_datetime(posts.upload_date))
    names, span = aliases(posts), pd.Timedelta(days=horizon)
    start = posts.loc[posts.split == "test", "upload_date"].min()
    dates = []
    for as_of in pd.date_range(start, posts.upload_date.max() - span, freq=f"{step}D"):
        window = posts[(posts.upload_date >= as_of) & (posts.upload_date < as_of + span)]
        actual = window.groupby(window.creator.map(names)).view_count.median()
        c, _ = candidates(posts, model, ("skincare", "sunscreen"), (), as_of)
        actual = actual[actual.index.isin(c.index)]
        if len(actual) >= 2 * k:
            dates.append({"date": str(as_of.date()), "creators": len(actual),
                          **ranking({"model": c.pred, "usual_views": c.usual}, actual, k)})
    mean = {name: {m: float(np.mean([d[name][m] for d in dates])) for m in ("spearman", "top_hits")}
            for name in ("model", "usual_views")} if dates else {}
    return {"note": "Creators with no post in the window are left out. Windows overlap.",
            "planning_dates": len(dates), "mean": mean, "by_date": dates}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--data", default="data")
    data = Path(p.parse_args().data)
    out = rank_by_date(pd.read_csv(data / "processed" / "posts.csv"), joblib.load(data / "model" / "intel.joblib"))
    (data / "model" / "ranking.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out["mean"], indent=2))


if __name__ == "__main__":
    main()
