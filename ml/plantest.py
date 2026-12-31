"""Real later views: our picks against the most-followed creators, same budget and prices."""
import argparse
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from ml.engine import aliases, candidates, make_plan

def most_followed(price, ranked, budget, max_posts=2, cap=0.25):
    left, picks = budget, {}
    for name in ranked:
        k = int(min(max_posts, cap * budget // price[name], left // price[name]))
        if k:
            picks[name] = k
            left -= k * price[name]
    return picks

def plan_test(posts, model, followers, budget=1_000_000, brand=("skincare", "sunscreen"),
              horizon=60, step=30):
    posts = posts.assign(upload_date=pd.to_datetime(posts.upload_date))
    followers = followers.assign(date=pd.to_datetime(followers.date))
    names, span = aliases(posts), pd.Timedelta(days=horizon)
    start = posts.loc[posts.split == "test", "upload_date"].min()
    rows = []
    for as_of in pd.date_range(start, posts.upload_date.max() - span, freq=f"{step}D"):
        window = posts[(posts.upload_date >= as_of) & (posts.upload_date < as_of + span)]
        later = {names[h]: g.sort_values(["upload_date", "post"]).view_count.to_numpy()
                 for h, g in window.groupby("creator")}
        subs = (followers[followers.date < as_of].sort_values("date")
                .groupby("creator").subs.last().rename(index=names))
        c, _ = candidates(posts, model, brand, (), as_of)
        known = [n for n in c.index if n in subs.index]
        none = np.array([])
        # two_later_posts uses hindsight; all_known does not (a creator who stops posting scores 0).
        for rule, need in (("two_later_posts", 2), ("all_known", 0)):
            pool = [n for n in known if len(later.get(n, none)) >= need]
            if not pool:
                continue
            pc, ps = c.loc[pool], subs.loc[pool]
            ranked = ps.sort_values(ascending=False, kind="stable").index
            on_topic = ranked[(pc.fit.loc[ranked] >= 0.1).to_numpy()]
            prices = {"per usual view": np.maximum(5000, pc.usual * 0.5),  # both SIMULATED
                      "per subscriber": np.maximum(5000, ps * 0.1)}
            for pricing, price in prices.items():
                price = price.round(-2)
                plan = make_plan(pc.assign(price=price), budget)
                strategies = {
                    "ours": {p["creator"]: p["posts"] for p in plan["picks"]},
                    "most_followed": most_followed(price, ranked, budget),
                    "most_followed_on_topic": most_followed(price, on_topic, budget)}
                for strategy, picks in strategies.items():
                    rows.append({
                        "cutoff": str(as_of.date()), "pool_rule": rule, "pricing": pricing,
                        "strategy": strategy, "pool": len(pool), "creators": len(picks),
                        "posts": sum(picks.values()),
                        "empty_slots": sum(max(0, k - len(later.get(n, none)))
                                           for n, k in picks.items()),
                        "spent": float(sum(price[n] * k for n, k in picks.items())),
                        "real_views": int(sum(later.get(n, none)[:k].sum()
                                              for n, k in picks.items()))})
    if not rows:
        raise ValueError("No cutoff has enough later data")
    rows = pd.DataFrame(rows)
    summary = {}
    for (rule, pricing), group in rows.groupby(["pool_rule", "pricing"]):
        views = group.pivot(index="cutoff", columns="strategy", values="real_views")
        summary[f"{rule} | {pricing}"] = {
            base: {"our_views": int(views.ours.sum()), "their_views": int(views[base].sum()),
                   "cutoffs_won": int((views.ours > views[base]).sum()), "cutoffs": len(views)}
            for base in ("most_followed", "most_followed_on_topic")}
    return rows, summary

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--data", default="data")
    p.add_argument("--budget", type=float, default=1_000_000)
    a = p.parse_args()
    data = Path(a.data)
    rows, summary = plan_test(pd.read_csv(data / "processed" / "posts.csv"),
                              joblib.load(data / "model" / "intel.joblib"),
                              pd.read_csv(data / "processed" / "followers.csv"), a.budget)
    rows.to_csv(data / "model" / "plan_test.csv", index=False)
    (data / "model" / "plan_test.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    main()
