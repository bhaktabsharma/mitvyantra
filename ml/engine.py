"""Turn model ranges and agent findings into a plan. Creator prices are SIMULATED."""
import argparse
import json
import time
import joblib
import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint, milp
from ml.agents import TOPICS, audit, trend_scout
from ml.panel import CLEAN, panel, effect
from ml.train import features

def next_posts(posts, model, as_of):
    d = posts.assign(upload_date=pd.to_datetime(posts.upload_date))
    hist = features(d[d.upload_date < as_of])
    rows = []
    for creator, h in hist.groupby("creator"):
        last, recent = h.iloc[-1], h.tail(10)
        gap = (as_of - last.upload_date).days
        if gap > 90:  # inactive
            continue
        fmt = h.fmt.mode().iat[0]
        rows.append({"creator": creator, "post": "next", "upload_date": as_of, "target": 0.0,
                     "title": "" if fmt == "other" else fmt, "tags": "",
                     "duration": recent.duration.median(), "days_since": gap,
                     "usual_log_views": np.median(np.log1p(recent.view_count)),
                     "n_history": last.n_history + 1})
    if not rows:
        raise ValueError("No active creators before this date")
    f = features(pd.concat([hist, pd.DataFrame(rows)], ignore_index=True))
    f = f[f.post == "next"].set_index("creator")
    typical = hist.groupby("creator")[["title_len", "n_tags"]].median()
    f["title_len"], f["n_tags"] = typical.title_len, typical.n_tags
    x = f[model["features"]]
    mid = model["point"].predict(x)
    low = np.minimum(model["low"].predict(x) - model["margin"], mid)
    high = np.maximum(model["high"].predict(x) + model["margin"], mid)
    def views(t):
        return np.expm1(f.usual_log_views + t).clip(lower=0).round()
    return pd.DataFrame({"usual": views(0), "pred": views(mid),
                         "low": views(low), "high": views(high)})

def why_unspent(left, budget, price, count, most, clean, eligible):
    """One sentence on why money is left over, checked against the limits in order."""
    if left < 1:
        return ""
    if not eligible.any():
        return "no creator posts enough about these topics, or every one that does uses an avoid term"
    room = np.asarray(count) < most
    if not room.any():
        return "no eligible creator can take another post within the post and spend limits"
    if price[room].min() > left:
        return "the cheapest further post costs more than what is left"
    fits = room & np.asarray(price <= left)
    review = (count * price)[~clean].sum()
    if not (fits & np.asarray(clean)).any() and review + price[fits].min() > 0.3 * budget:
        return "the only posts that fit are from creators under review, who are capped at 30% of the budget together"
    return "the solver found no better combination within its tolerance"

def make_plan(c, budget, rate=0.5, floor=5000, max_posts=2, include=(), max_creators=10):
    if not (np.isfinite(budget) and budget > 0):
        raise ValueError("Budget must be a positive number")
    if c.empty:
        raise ValueError("No creators to choose from")
    price = c["price"] if "price" in c else np.maximum(floor, c.usual * rate).round(-2)
    numbers = np.column_stack([price, c.usual, c.pred, c.low, c.high, c.fit, c.growth]).astype(float)
    if not np.isfinite(numbers).all() or (price <= 0).any() or not c.fit.between(0, 1).all():
        raise ValueError("Creator data has a missing or out-of-range number")
    if not c.status.isin(["no unusual pattern", "check", "not enough data"]).all():
        raise ValueError("Unknown audit status")
    wide = c.get("abstain", pd.Series(False, index=c.index))  # insufficient evidence
    clean = c.status == "no unusual pattern"
    clean &= ~wide
    eligible = (c.fit >= 0.1) & (c.avoid == 0)
    # Policy: unclear creators count at the low estimate, get one post and limited money.
    value = (np.where(clean, c.pred, c.low) * (0.5 + 0.5 * c.fit)
             * (1 + c.growth.clip(-0.2, 0.2)))
    limit = np.where(clean, 0.25, 0.15) * budget
    most = np.minimum(np.floor(limit / price), np.where(clean, max_posts, 1))
    most = np.where(eligible, most, 0)
    spend = np.vstack([price, price * ~clean])
    absent = sorted(set(include) - set(c.index))
    if absent:
        raise ValueError(f"There is no active creator {', '.join(absent)} in this plan's data.")
    forced = c.index.isin(include).astype(int)
    for i in np.flatnonzero(forced):
        if most[i] == 0:
            r = c.iloc[i]
            why = ("they use a term you asked to avoid" if r.avoid else
                   "too little of their content is on your topics" if r.fit < 0.1 else "their price is above the per-creator limit")
            raise ValueError(f"I cannot add {c.index[i]}: {why}.")
    needed = spend @ forced
    if needed[0] > budget or needed[1] > 0.3 * budget:
        raise ValueError(f"The added creators ({', '.join(sorted(include))}) do not fit the budget limits.")
    n, k = len(c), max(max_creators, int(forced.sum()))
    # x = posts per creator, y = 1 if the creator is used: x <= most*y and sum(y) <= k
    res = milp(np.r_[-value.to_numpy(), np.zeros(n)], integrality=np.ones(2 * n),
               bounds=Bounds(np.r_[forced, np.zeros(n)], np.r_[most, np.ones(n)]),
               constraints=[LinearConstraint(np.hstack([spend, np.zeros_like(spend)]), -np.inf, [budget, 0.3 * budget]),
                            LinearConstraint(np.hstack([np.eye(n), -np.diag(most)]), -np.inf, 0),
                            LinearConstraint(np.r_[np.zeros(n), np.ones(n)], -np.inf, k)],
               options={"time_limit": 20})
    if res.x is None:
        raise RuntimeError(res.message)
    count = pd.Series(np.round(res.x[:n]).astype(int), index=c.index)

    cost = count * price
    if not ((count >= forced).all() and (count <= most).all() and cost.sum() <= budget + 1e-6
            and cost[~clean].sum() <= 0.3 * budget + 1e-6):
        raise RuntimeError("The solver result breaks a constraint")

    why_not = {}
    for i, name in enumerate(c.index):
        if count[name]:
            continue
        r = c.loc[name]
        why_not[name] = ("uses a term to avoid" if r.avoid else
                         "too little on the brand's topics" if r.fit < 0.1 else
                         "price is above the per-creator limit" if most[i] == 0 else
                         "its range is very wide, so it counts at its low estimate" if r.get("abstain", False)
                         else "flagged for a check, so it is ranked on its low estimate" if r.status == "check" else
                         "there is not enough data to audit it, so it is ranked on its low estimate" if r.status != CLEAN
                         else "less value for the money than the picks")
    spread = (c.high + 1) / (c.low + 1)  # confidence: low if flagged, high if clean and narrower than the median
    picks = [{"creator": n, "posts": int(k), "cost": float(price[n] * k),
              "usual_views": int(c.usual[n]), "typical_views_per_post": int(c.pred[n]),
              "range_80": [int(c.low[n]), int(c.high[n])], "topic_fit": float(c.fit[n]),
              "confidence": "low" if not clean[n] else "high" if spread[n] <= spread.median() else "medium",
              "audit": c.status[n], "to_check": c.notes[n],
              "wrong_if": f"a post gets under {int(c.low[n]):,} views"}
             for n, k in count[count > 0].items()]
    spent = sum(p["cost"] for p in picks)
    gave_up = c.loc[list(why_not)].nlargest(3, "pred")
    return {"budget": budget, "spent": spent, "unspent": budget - spent,
            "total_range": [sum(p["range_80"][i] * p["posts"] for p in picks) for i in (0, 1)],
            "unspent_reason": f"the limit of {k} creators is reached" if len(picks) >= k and budget - spent >= price.min()
            else why_unspent(budget - spent, budget, price, count, most, clean, eligible),
            "solver": "optimal" if res.status == 0 else "time limit",
            "prices": "SIMULATED",
            "rough_total_views": sum(p["typical_views_per_post"] * p["posts"] for p in picks),
            "picks": picks,
            "gave_up": [{"creator": n, "typical_views": int(r.pred), "why": why_not[n]}
                        for n, r in gave_up.iterrows()],
            "why_not": why_not,
            "creators": {n: {"usual_views": int(r.usual), "typical_views": int(r.pred),
                             "range_80": [int(r.low), int(r.high)], "price": float(price[n]),
                             "audit": r.status, "to_check": r.notes, "topic_fit": round(float(r.fit), 2),
                             "uses_avoid": bool(r.avoid)} for n, r in c.iterrows()}}

def aliases(posts):
    return {h: f"C{i:03d}" for i, h in enumerate(sorted(posts.creator.unique()), 1)}

def candidates(posts, model, brand, avoid, as_of, seconds=None):
    ticks = [time.perf_counter()]
    trends = trend_scout(posts, as_of)
    ticks.append(time.perf_counter())
    intel = next_posts(posts, model, as_of)
    ticks.append(time.perf_counter())
    c = intel.join(audit(posts, as_of, brand, avoid), how="inner")
    ticks.append(time.perf_counter())
    c["abstain"] = np.log1p(c.high) - np.log1p(c.low) > model["max_width"]
    if seconds is not None:
        seconds.extend(np.diff(ticks))
    c = c.rename(index=aliases(posts))
    c["growth"] = [trends.get(t, {}).get("growth", 0.0) for t in c.topic]
    return c, trends

def prepare(posts, model, brand, avoid, as_of, exclude, seconds=None):
    if as_of is None:  # start of the test period, which the model has not seen
        as_of = posts.loc[posts.split == "test", "upload_date"].min()
    as_of = pd.Timestamp(as_of)
    c, trends = candidates(posts, model, brand, avoid, as_of, seconds)
    c = c.drop(index=list(exclude), errors="ignore")
    if c.empty:
        raise ValueError("No creators left after exclusions")
    return c, trends, as_of

def scenarios(posts, model, budget=1_000_000, brand=("skincare", "sunscreen"), avoid=(), as_of=None, exclude=(), include=(), max_creators=10):
    """Solve again at other budgets and under other rules. No constraint is ever relaxed."""
    c = prepare(posts, model, brand, avoid, as_of, exclude)[0]

    def solve(label, limit, pool=c, **rules):
        try:
            plan = make_plan(pool, limit, include=include, max_creators=max_creators, **rules)
        except ValueError:
            if not include:
                raise
            plan, label = make_plan(pool, limit, **rules), f"{label} (added creators do not fit)"
        bought = {x["creator"]: x["posts"] for x in plan["picks"]}
        return {"label": label, "budget": limit, "spent": plan["spent"], "posts": sum(bought.values()), "creators": sorted(bought),
                "typical_views": int(sum(c.pred[name] * k for name, k in bought.items())),
                "low_views": int(sum(c.low[name] * k for name, k in bought.items()))}

    alternatives = [solve("Current rules", budget), solve("One post per creator", budget, max_posts=1),
                    solve("Judged at the low estimate", budget, c.assign(pred=c.low))]
    if (c.status == CLEAN).any():
        alternatives.append(solve("Unflagged creators only", budget, c[c.status == CLEAN]))
    return {"budgets": [solve(f"{p}%", max(1.0, float(round(budget * p / 100)))) for p in (50, 75, 100, 125, 150)],
            "alternatives": alternatives}

def run(posts, model, budget=1_000_000, brand=("skincare", "sunscreen"), avoid=(), as_of=None,
        exclude=(), include=(), max_creators=10):
    seconds = []
    c, trends, as_of = prepare(posts, model, brand, avoid, as_of, exclude, seconds)
    plan = make_plan(c, budget, include=include, max_creators=max_creators)
    free = make_plan(c, budget, include=include, max_creators=len(c))
    plan["limit_cost"] = free["rough_total_views"] - plan["rough_total_views"]
    unflagged = make_plan(c.assign(status=CLEAN), budget, include=include, max_creators=max_creators)  # what-if, only to show the audit's effect
    rules = {"include": include, "max_creators": max_creators}
    effects = [
        effect("Influencer Intel", "the model's prediction (usual views instead)", c, plan,
               make_plan(c.assign(pred=c.usual), budget, **rules), views=False),  # its views would only score itself
        effect("Trend Scout", "the topic trend", c, plan, make_plan(c.assign(growth=0.0), budget, **rules)),
        effect("Campaign Auditor", "the audit flags", c, plan, unflagged)]
    read = int((pd.to_datetime(posts.upload_date) < as_of).sum())
    return {"as_of": str(as_of.date()), **plan, "trends": trends, "effects": effects,
            **panel(c, trends, plan, unflagged, avoid, read, seconds)}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--posts", default="data/processed/posts.csv")
    p.add_argument("--model", default="data/model/intel.joblib")
    p.add_argument("--budget", type=float, default=1_000_000)
    p.add_argument("--brand", nargs="+", choices=list(TOPICS), default=["skincare", "sunscreen"])
    p.add_argument("--avoid", nargs="*", default=[])
    p.add_argument("--as-of")
    a = p.parse_args()
    plan = run(pd.read_csv(a.posts), joblib.load(a.model), a.budget, a.brand, a.avoid, a.as_of)
    print(json.dumps(plan, indent=2))

if __name__ == "__main__":
    main()
