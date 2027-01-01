"""Influencer Intel: fit on older posts, choose on validation, calibrate an 80% range, test later."""
import argparse
import json
import sys
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.base import clone
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from ml.disclosures import EVALUATION
from ml.stats import creator_bootstrap

FORMATS = {"tutorial": r"tutorial|how to|diy", "review": r"review|tested|first impression",
           "routine": r"routine|get ready|grwm", "haul": r"haul|unboxing"}
FEATURES = ["usual_log_views", "n_history", "days_since", "log_duration", "title_len",
            "n_tags", "month", "weekday", "momentum", "fmt_lift", "n_fmt"]

def features(posts):
    d = posts.sort_values(["creator", "upload_date", "post"]).reset_index(drop=True)
    d["upload_date"] = pd.to_datetime(d.upload_date)
    title = d.title.fillna("").astype(str).str.lower()
    d["fmt"] = np.select([title.str.contains(p) for p in FORMATS.values()],
                         list(FORMATS), "other")
    d["log_duration"] = np.log1p(pd.to_numeric(d.duration, errors="coerce").fillna(0))
    d["title_len"] = title.str.len()
    tags = d["tags"].fillna("") if "tags" in d else pd.Series("", index=d.index)
    d["n_tags"] = tags.map(lambda t: sum(bool(x.strip()) for x in str(t).split(",")))
    d["month"], d["weekday"] = d.upload_date.dt.month, d.upload_date.dt.day_of_week

    momentum, lift, count = (np.zeros(len(d)) for _ in range(3))
    y, dates, fmt = d.target.to_numpy(), d.upload_date.to_numpy(), d.fmt.to_numpy()
    for idx in d.groupby("creator").indices.values():
        earlier = np.searchsorted(dates[idx], dates[idx], side="left")
        for i, n in zip(idx, earlier):
            past = idx[:n]
            if n:
                momentum[i] = y[past[-3:]].mean()
            same = past[fmt[past] == fmt[i]]
            if len(same):
                lift[i] = y[same].sum() / (len(same) + 5)  # shrink small samples
                count[i] = len(same)
    return d.assign(momentum=momentum, fmt_lift=lift, n_fmt=count)

def mae(y, p):
    return float(np.mean(np.abs(y - p)))

def diagnostics(y, pred, inside, history):
    """Calibration by group and the spread of errors, all on the test posts."""
    def table(codes, names):
        return [{"group": names[i], "n": int(m.sum()), "predicted": float(np.exp(np.median(pred[m]))),
                 "actual": float(np.exp(np.median(y[m]))), "coverage": float(inside[m].mean())}
                for i in np.unique(codes) for m in [codes == i]]
    band = np.digitize(pred, np.quantile(pred, [0.2, 0.4, 0.6, 0.8]))
    counts, edges = np.histogram(y - pred, bins=15)
    return {"calibration": {"by_prediction": table(band, ["lowest fifth", "second", "middle", "fourth", "highest fifth"]),
                            "by_history": table(np.digitize(history, [10, 30, 100]),
                                                ["under 10 posts", "10 to 29", "30 to 99", "100 or more"])},
            "residuals": {"counts": counts.tolist(), "edges": edges.tolist()}}

def check_model(model):
    """Refuse a model file that this code and library version did not produce."""
    if (not {"point", "low", "high", "margin", "features", "max_width"} <= set(model) or model["features"] != FEATURES
            or model.get("sklearn", "").split(".")[:2] != sklearn.__version__.split(".")[:2]):
        raise ValueError("The model file is out of date. Run: python -m ml.train")
    return model

def train(posts, outdir):
    d = features(posts)
    tr, va, ca, te = (d[d.split == s] for s in ("train", "valid", "calib", "test"))
    if min(map(len, (tr, va, ca, te))) == 0:
        raise ValueError("Every split needs at least one post")

    models = {
        "ridge": make_pipeline(StandardScaler(), Ridge()),
        "random_forest": RandomForestRegressor(n_estimators=200, min_samples_leaf=10,
                                               random_state=42, n_jobs=-1),
        "boosting": HistGradientBoostingRegressor(loss="absolute_error", random_state=42)}
    valid = {n: mae(va.target, m.fit(tr[FEATURES], tr.target).predict(va[FEATURES]))
             for n, m in models.items()}
    best = min(valid, key=valid.get)

    low, high = (HistGradientBoostingRegressor(loss="quantile", quantile=q, random_state=42)
                 .fit(tr[FEATURES], tr.target) for q in (0.1, 0.9))
    # Conformal calibration: widen or narrow the range using a later, unseen slice.
    score = np.maximum(low.predict(ca[FEATURES]) - ca.target.to_numpy(),
                       ca.target.to_numpy() - high.predict(ca[FEATURES]))
    level = min(1.0, np.ceil((len(ca) + 1) * 0.8) / len(ca))
    margin = float(np.quantile(score, level, method="higher"))

    # Abstain on the widest 5% of ranges, but only if they really were less accurate on the calibration slice.
    width = high.predict(ca[FEATURES]) - low.predict(ca[FEATURES]) + 2 * margin
    limit = float(np.quantile(width, 0.95))
    error, widest = np.abs(ca.target.to_numpy() - models[best].predict(ca[FEATURES])), width > limit
    active = False
    if widest.sum() > 1 and (~widest).sum() > 1:  # the gap must exceed two standard errors, not just be positive
        a, b = error[widest], error[~widest]
        gap, noise = a.mean() - b.mean(), np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
        print(f"abstention check: gap {gap:.3f}, standard error {noise:.3f}", file=sys.stderr)
        active = bool(gap > 2 * noise)
    max_width = limit if active else float("inf")

    y = te.target.to_numpy()
    pred = models[best].predict(te[FEATURES])
    lo = np.minimum(low.predict(te[FEATURES]) - margin, pred)
    hi = np.maximum(high.predict(te[FEATURES]) + margin, pred)
    inside = (y >= lo) & (y <= hi)
    usual = te.usual_log_views.to_numpy()
    recent = np.log1p(te.recent_avg_views.to_numpy()) - usual

    report = {
        "chosen": best, "valid_mae_log": valid,
        "rows": {"train": len(tr), "valid": len(va), "calib": len(ca), "test": len(te)},
        "test_mae_log": {"model": mae(y, pred), "recent_average": mae(y, recent),
                         "recent_median": mae(y, 0)},
        "test_rmse_log": float(np.sqrt(np.mean((y - pred) ** 2))),
        "test_r2": float(1 - np.sum((y - pred) ** 2) / np.sum((y - y.mean()) ** 2)),
        "coverage_of_80_range": float(inside.mean()),
        "by_format": {f: {"n": int(m.sum()), "model_mae": mae(y[m], pred[m]),
                          "median_mae": mae(y[m], 0), "coverage": float(inside[m].mean())}
                      for f in np.unique(te.fmt) for m in [te.fmt.to_numpy() == f]},
        "llm_baseline": "not run", "disclosure": EVALUATION,
        "synthetic": "synthetic" in posts}
    report["mae_difference_95ci"] = {
        name: creator_bootstrap(te.creator.to_numpy(), np.abs(y - pred), np.abs(y - base))
        for name, base in (("recent_average", recent), ("recent_median", np.zeros_like(y)))}
    report.update(diagnostics(y, pred, inside, te.n_history.to_numpy()))
    wide = (hi - lo) > max_width
    report["abstention"] = {"active": active, "share_of_test": float(wide.mean()),
                            "mae_abstained": mae(y[wide], pred[wide]) if wide.any() else None,
                            "mae_kept": mae(y[~wide], pred[~wide]) if (~wide).any() else None}
    rest = [f for f in FEATURES if f not in ("momentum", "fmt_lift", "n_fmt")]
    report["mae_log_without_momentum_and_format"] = mae(
        y, clone(models[best]).fit(tr[rest], tr.target).predict(te[rest]))

    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    def views(t):
        return np.round(np.clip(np.expm1(usual + t), 0, None))
    te[["creator", "post", "upload_date", "fmt", "view_count"]].assign(
        pred_views=views(pred), low_views=views(lo), high_views=views(hi)
    ).to_csv(out / "test_predictions.csv", index=False)
    joblib.dump({"point": models[best], "low": low, "high": high, "margin": margin,
                 "features": FEATURES, "max_width": max_width, "sklearn": sklearn.__version__}, out / "intel.joblib")
    (out / "evaluation.json").write_text(json.dumps(report, indent=2))
    return report

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--posts", default="data/processed/posts.csv")
    p.add_argument("--outdir", default="data/model")
    a = p.parse_args()
    print(json.dumps(train(pd.read_csv(a.posts), a.outdir), indent=2))

if __name__ == "__main__":
    main()
