"""Build SYNTHETIC data so the screen can be tried. Never report anything it shows."""
from pathlib import Path
import numpy as np
import pandas as pd
from ml.ingest import process
from ml.train import train
from tests.test_train import fixture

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
    posts = process(pd.concat(parts), "demo")[0]
    (folder / "processed").mkdir(parents=True, exist_ok=True)
    posts.to_csv(folder / "processed" / "posts.csv", index=False)
    train(posts, folder / "model")
    (folder / "DEMO").write_text("synthetic")

if __name__ == "__main__":
    build("data_demo")
