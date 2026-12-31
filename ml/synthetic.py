"""SYNTHETIC data for tests and the demo. It is never evidence about real creators."""
from pathlib import Path
import numpy as np
import pandas as pd
from ml.ingest import process
from ml.train import train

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

def build(folder):
    folder, rng, parts = Path(folder), np.random.default_rng(1), []
    for k in range(8):
        f = fixture()
        f["channel_id"] += str(k)
        f["display_id"] += f"-{k}"
        f["title"] += " skincare"
        f["view_count"] = (f.view_count * rng.uniform(20, 80)).astype(int)
        f["like_count"] = (f.view_count * rng.uniform(.035, .045, len(f))).astype(int)
        parts.append(f)
    posts = process(pd.concat(parts).assign(synthetic=True), "demo-key-not-secret")[0]
    (folder / "processed").mkdir(parents=True, exist_ok=True)
    posts.to_csv(folder / "processed" / "posts.csv", index=False)
    train(posts, folder / "model")
    (folder / "DEMO").write_text("synthetic")

def is_synthetic(data):
    """True for the demo marker or for posts carrying the synthetic column."""
    data = Path(data)
    posts = data / "processed" / "posts.csv"
    return (data / "DEMO").exists() or (
        posts.exists() and "synthetic" in pd.read_csv(posts, nrows=0).columns)
