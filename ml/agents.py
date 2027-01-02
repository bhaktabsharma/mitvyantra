"""Trend Scout and Campaign Auditor. Both read only posts dated before as_of."""
import re
import numpy as np
import pandas as pd

TOPICS = {"sunscreen": r"sunscreen|sunblock|\bspf\b", "skincare": r"skin ?care|acne|moisturi",
          "makeup": r"make ?up|lipstick|foundation", "haircare": r"\bhair",
          "college": r"college|student|campus"}

def _past(posts, as_of):
    d = posts.assign(upload_date=pd.to_datetime(posts.upload_date))
    d = d[d.upload_date < as_of].copy()
    d["text"] = d.title.fillna("").astype(str)
    if "tags" in d:
        d["text"] += " " + d.tags.fillna("").astype(str)
    d["text"] = d.text.str.lower()
    return d

MIN_CREATORS = 3  # fewer than this and a free keyword gets no plan

def term_regex(term):
    return TOPICS.get(term) or rf"(?<!\w){re.escape(term)}(?:e?s)?(?!\w)"

def coverage(posts, as_of, terms):
    """How many creators use each term in at least a tenth of their last 30 posts."""
    d = _past(posts, as_of).sort_values("upload_date").groupby("creator").tail(30)
    return {t: int((d.text.str.contains(term_regex(t)).groupby(d.creator).mean() >= 0.1).sum()) for t in terms}

def trend_scout(posts, as_of, history=52, window=12, horizon=4):
    """Forecast each topic's share of posts; use the trend only if it beats 'no change'."""
    d = _past(posts, as_of)
    if d.empty or (as_of - d.upload_date.min()).days < history * 7:
        return {}
    week = ((as_of - d.upload_date).dt.days - 1) // 7
    d, week = d[week < history], week[week < history]
    order = range(history - 1, -1, -1)  # oldest to newest
    total = week.value_counts().reindex(order, fill_value=0).clip(lower=1)

    def line(y):
        slope, start = np.polyfit(np.arange(window), y, 1)
        return max(0.0, start + slope * (window + (horizon - 1) / 2))

    result = {}
    for topic, pattern in TOPICS.items():
        hit = week[d.text.str.contains(pattern)].value_counts()
        y = (hit.reindex(order, fill_value=0) / total).to_numpy()
        errors = np.array([(y[t:t + horizon].mean() - line(y[t - window:t]),
                            y[t:t + horizon].mean() - y[t - 4:t].mean())
                           for t in range(window, history - horizon + 1)])
        cut = len(errors) // 2
        early, held = errors[:cut], errors[cut + horizon - 1:]  # choose early, measure later; the gap stops overlap
        useful = np.abs(early[:, 0]).mean() < np.abs(early[:, 1]).mean()
        column = 0 if useful else 1
        now = float(y[-4:].mean())
        next_share = line(y[-window:]) if useful else now
        half = np.quantile(np.abs(held[:, column]), 0.8, method="higher")
        low, high = next_share - half, next_share + half
        result[topic] = {"now": now, "forecast": float(next_share),
                         "range": [float(max(0, low)), float(max(0, high))],
                         "growth": float(next_share / now - 1) if now else 0.0,
                         "beats_no_change": bool(useful), "held_out_windows": len(held),
                         "held_out_mae": {"chosen": float(np.abs(held[:, column]).mean()),
                                          "no_change": float(np.abs(held[:, 1]).mean())}, "posts": int(hit.sum()),
                         "history": [round(float(v), 4) for v in y[-26:]]}
    return result

def audit(posts, as_of, brand, avoid=()):
    """Unusual patterns are things to check, not proof of anything."""
    d = _past(posts, as_of)
    d["fit"] = d.text.str.contains("|".join(term_regex(b) for b in brand))
    terms = "|".join(re.escape(w.strip().lower()) for w in avoid if w.strip())
    d["avoid"] = d.text.str.contains(rf"(?<!\w)(?:{terms})(?:e?s)?(?!\w)") if terms else False
    d["like_rate"] = (d.like_count / d.view_count.replace(0, np.nan)
                      if "like_count" in d else np.nan)
    d["spike"] = d.target > np.log(5)
    for name, pattern in TOPICS.items():
        d["is_" + name] = d.text.str.contains(pattern)
    recent = d.sort_values("upload_date").groupby("creator").tail(30).groupby("creator")
    a = recent.agg(posts=("target", "size"), fit=("fit", "mean"), spikes=("spike", "mean"), like_rate=("like_rate", "median"))
    a["avoid"] = d.groupby("creator")["avoid"].sum()  # every past post, not only the last 30
    share = recent[["is_" + n for n in TOPICS]].mean()
    a["topic"] = share.idxmax(axis=1).str[3:].where(share.max(axis=1) > 0, "")
    spread = (a.like_rate - a.like_rate.median()).abs().median()
    z = 0.6745 * (a.like_rate - a.like_rate.median()) / spread if spread > 0 else a.like_rate * 0
    a["notes"] = [", ".join(f for f, on in (
        ("like rate far from this group", abs(score) > 3.5),
        ("many posts above 5x usual views", spikes > 0.1)) if on)
        for score, spikes in zip(z, a.spikes)]
    a["status"] = np.select([(a.posts < 10) | a.like_rate.isna(), a["notes"] != ""],
                            ["not enough data", "check"], "no unusual pattern")
    # Notes only: these thresholds are untested on real data, so they never change the status or the money.
    latest = d.sort_values("upload_date").groupby("creator").tail(5).groupby("creator")["target"].max()
    likes = recent["like_rate"].quantile([0.25, 0.75]).unstack()
    watch = [("a recent post got over 10x usual views", latest.reindex(a.index) > np.log(10)),
             ("like rates vary widely between posts", (likes[0.75] - likes[0.25]).reindex(a.index) > a.like_rate)]
    a["notes"] = [", ".join([note] * bool(note) + [text for text, on in watch if on[name]]) for name, note in a.notes.items()]
    return a
