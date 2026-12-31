"""Validate posts, hide creator IDs, build leakage-safe targets, split by time."""
import argparse
import hashlib
import hmac
import json
import os
from pathlib import Path
import numpy as np
import pandas as pd

REQUIRED = ["channel_id", "display_id", "upload_date", "crawl_date",
            "view_count", "duration", "title"]

def pseudonym(series, key):
    """Keyed HMAC-SHA256: stable for one key, not reversible without it."""
    return series.map(lambda x: hmac.new(key.encode(), str(x).encode(), hashlib.sha256).hexdigest()[:16])

def process(raw, salt, min_age_days=60, window=10, min_history=5):
    missing = set(REQUIRED) - set(raw.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    d = raw.copy()
    report = {"rows_in": len(d),
              "missing_values": {c: int(d[c].isna().sum()) for c in REQUIRED}}
    for c in ("upload_date", "crawl_date"):
        d[c] = pd.to_datetime(d[c], errors="coerce", format="mixed").dt.normalize()
    d["view_count"] = pd.to_numeric(d["view_count"], errors="coerce")
    d = d.dropna(subset=["channel_id", "display_id", "upload_date", "crawl_date", "view_count"])
    report["invalid_rows"] = report["rows_in"] - len(d)
    report["duplicates"] = int(d.duplicated("display_id").sum())
    d = d.drop_duplicates("display_id")
    # Very new posts are still gathering views, so they are not comparable.
    old_enough = (d.crawl_date - d.upload_date).dt.days >= min_age_days
    report["too_new"] = int((~old_enough).sum())
    d = d[old_enough & (d.view_count >= 0)]

    d = d.assign(creator=pseudonym(d.channel_id, salt), post=pseudonym(d.display_id, salt))
    d = d.drop(columns=["channel_id", "display_id"])
    d = d.sort_values(["creator", "upload_date", "post"]).reset_index(drop=True)

    # "Usual" = median of the creator's previous posts from strictly earlier dates.
    log_views = np.log1p(d.view_count.to_numpy(float))
    dates = d.upload_date.to_numpy()
    usual = np.full(len(d), np.nan)
    recent, gap, seen = usual.copy(), usual.copy(), usual.copy()
    views = d.view_count.to_numpy(float)
    for idx in d.groupby("creator").indices.values():
        earlier = np.searchsorted(dates[idx], dates[idx], side="left")
        for i, n in zip(idx, earlier):
            if n >= min_history:
                history = idx[max(0, n - window):n]
                usual[i] = np.median(log_views[history])
                recent[i] = views[history].mean()
                gap[i] = (dates[i] - dates[idx[n - 1]]) / np.timedelta64(1, "D")
                seen[i] = n
    d["usual_log_views"] = usual
    d["recent_avg_views"], d["days_since"], d["n_history"] = recent, gap, seen
    d["target"] = log_views - usual  # above 0 = better than usual
    d = d.dropna(subset=["target"]).reset_index(drop=True)
    if d.empty:
        raise ValueError("No posts left with enough history")

    c1, c2, c3 = d.upload_date.quantile([0.60, 0.75, 0.85])
    d["split"] = np.select([d.upload_date <= c1, d.upload_date <= c2, d.upload_date <= c3],
                           ["train", "valid", "calib"], "test")
    report.update(rows_out=len(d), creators=int(d.creator.nunique()),
                  first=str(d.upload_date.min().date()), last=str(d.upload_date.max().date()),
                  splits=d.split.value_counts().to_dict())
    return d, report

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--input", default="data/raw/sample.jsonl.gz")
    p.add_argument("--outdir", default="data/processed")
    a = p.parse_args()
    salt = os.environ.get("ANON_SALT")
    if not salt or len(salt) < 16:
        raise SystemExit("Set ANON_SALT to a secret random string of 16+ characters")
    data, report = process(pd.read_json(a.input, lines=True), salt)
    report["raw_sha256"] = hashlib.sha256(Path(a.input).read_bytes()).hexdigest()
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    data.to_csv(out / "posts.csv", index=False)
    (out / "quality.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()
