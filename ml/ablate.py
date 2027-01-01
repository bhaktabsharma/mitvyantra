"""Compare feature changes on the validation split only. Test posts are dropped before anything runs."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.decomposition import TruncatedSVD
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.feature_extraction.text import TfidfVectorizer

from ml.train import FEATURES, features, mae


def history(d):
    """Volatility and days between posts, from strictly earlier dates."""
    vol, gap = np.zeros(len(d)), np.zeros(len(d))
    y, dates = d.target.to_numpy(), d.upload_date.to_numpy()
    for idx in d.groupby("creator").indices.values():
        for i, n in zip(idx, np.searchsorted(dates[idx], dates[idx], side="left")):
            past = idx[:n][-10:]
            if len(past) > 1:
                vol[i] = y[past].std()
                gap[i] = (dates[past[-1]] - dates[past[0]]) / np.timedelta64(1, "D") / (len(past) - 1)
    return d.assign(volatility=vol, cadence=gap)


def ablate(posts):
    d = history(features(posts[posts.split.isin(["train", "valid"])]))
    train, valid = d.split == "train", d.split == "valid"
    text = d.title.fillna("") + " " + (d["tags"].fillna("") if "tags" in d else "")
    tfidf = TfidfVectorizer(max_features=2000, min_df=3).fit(text[train])
    matrix = tfidf.transform(text)
    svd = TruncatedSVD(max(1, min(16, matrix.shape[1] - 1)), random_state=42).fit(matrix[train.to_numpy()])
    words = pd.DataFrame(svd.transform(matrix), index=d.index).add_prefix("text_")
    d = d.join(words)
    sets = {"base": FEATURES, "history": FEATURES + ["volatility", "cadence"], "text": FEATURES + list(words),
            "history_and_text": FEATURES + ["volatility", "cadence", *words]}
    scores = {}
    for name, columns in sets.items():
        model = HistGradientBoostingRegressor(loss="absolute_error", random_state=42).fit(d.loc[train, columns], d.target[train])
        scores[name] = mae(d.target[valid], model.predict(d.loc[valid, columns]))
    return {"split": "validation", "posts": int(valid.sum()), "mae_log": scores}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--posts", default="data/processed/posts.csv")
    p.add_argument("--outdir", default="data/model")
    a = p.parse_args()
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    report = ablate(pd.read_csv(a.posts))
    (out / "ablation.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
