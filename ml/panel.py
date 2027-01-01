"""Inspectable results from the three agents and how their conflicts were settled. No language model."""
from ml.disclosures import EVALUATION

CLEAN = "no unusual pattern"

def agent(name, seconds, inputs, findings, evidence, uncertainty, warnings, limitations, ok=True):
    status = "insufficient data" if not ok else "warnings" if warnings else "ok"
    return {"agent": name, "status": status, "seconds": round(float(seconds), 3), "inputs": inputs, "findings": findings,
            "evidence": evidence, "uncertainty": uncertainty, "warnings": warnings, "limitations": limitations}

def effect(name, without, c, plan, other, views=True):
    """How the picks differ when one agent's input is removed."""
    now, alt = ({x["creator"]: x["posts"] for x in p["picks"]} for p in (plan, other))
    changed = sorted(n for n in set(now) | set(alt) if now.get(n, 0) != alt.get(n, 0))
    return {"agent": name, "without": without,
            "changed": [{"creator": n, "with": now.get(n, 0), "without": alt.get(n, 0)} for n in changed],
            "views": int(sum(int(c.pred[n]) * (now.get(n, 0) - alt.get(n, 0)) for n in changed)) if views else None}

def panel(c, trends, plan, unflagged, avoid, posts_read, seconds):
    top, flagged = c.nlargest(5, "pred"), c[c.status != CLEAN]
    items = trends.items()
    agents = [
        agent("Trend Scout", seconds[0], [f"{posts_read:,} posts before the planning date"],
              [f"{t}: share {v['now']:.1%}, forecast {v['forecast']:.1%}" for t, v in items],
              [f"{t}: held-out error {v['held_out_mae']['chosen']:.3f}, no-change {v['held_out_mae']['no_change']:.3f}" for t, v in items],
              [f"{t}: range {v['range'][0]:.1%} to {v['range'][1]:.1%} ({v['held_out_windows']} overlapping windows)" for t, v in items],
              [f"{t}: trend did not beat 'no change' in earlier windows, so none is used" for t, v in items if not v["beats_no_change"]],
              ["Share of posts is not audience demand. Few, overlapping windows make ranges rough."], bool(trends)),
        agent("Influencer Intel", seconds[1], [f"{len(c)} active creators"],
              [f"{n}: {int(r.pred):,} predicted views per post" for n, r in top.iterrows()],
              [f"{n}: usual {int(r.usual):,} views" for n, r in top.iterrows()],
              [f"{n}: 80% range {int(r.low):,} to {int(r.high):,}" for n, r in top.iterrows()],
              [f"{n}: range too wide to rely on" for n, r in top.iterrows() if r.get("abstain", False)], [EVALUATION]),
        agent("Campaign Auditor", seconds[2], [f"{len(c)} creators", f"Avoid terms: {', '.join(avoid) or 'none'}"],
              [f"{len(c) - len(flagged)} with no unusual pattern, {len(flagged)} to check or lacking data",
               f"{int((c.avoid > 0).sum())} used an avoid term"],
              [f"{n}: {r.notes or r.status}" for n, r in flagged.head(10).iterrows()],
              ["Rule-based flags, no probability attached"],
              [f"{len(flagged)} creators need a manual check"] if len(flagged) else [],
              ["Reads titles and tags only. An anomaly is not proof of fraud."])]

    now, free = ({x["creator"]: x["posts"] for x in p["picks"]} for p in (plan, unflagged))

    def falling(name):
        t = trends.get(c.topic[name], {})
        return bool(t.get("beats_no_change")) and t["growth"] < 0

    conflicts = []
    for n, r in top.iterrows():
        against = []
        if r.avoid:
            against.append(("Campaign Auditor", "uses a term to avoid", "Hard rule: excluded whatever the prediction.",
                            "you stop avoiding that term."))
        elif r.fit < 0.1:
            against.append(("Campaign Auditor", "little on the brand's topics", "Hard rule: excluded whatever the prediction.",
                            "more of their recent posts cover your topics."))
        elif r.status != CLEAN:
            against.append(("Campaign Auditor", r.notes or r.status, "Not proof, so: low estimate, one post, at most 15% of budget.",
                            "newer posts no longer raise the flag."))
        if r.get("abstain", False):
            against.append(("Influencer Intel", "its own range is very wide", "Counted at the low estimate, one post, at most 15% of budget.",
                            "a steadier posting history narrows the range."))
        if falling(n):
            against.append(("Trend Scout", f"{r.topic} share forecast to fall", "Value lowered by the fall, at most 20%.",
                            "the forecast stops falling."))
        if against:
            conflicts.append({"creator": n, "for": f"Influencer Intel: {int(r.pred):,} predicted views",
                              "against": [dict(zip(("agent", "says", "rule", "would_change"), a)) for a in against],
                              "posts": now.get(n, 0), "posts_without_flags": free.get(n, 0)})
    return {"agents": agents, "resolution": {
        "agreed": [n for n in now if c.status[n] == CLEAN and not falling(n)], "conflicts": conflicts,
        "stance": "Audit flags changed the allocation: the plan is more cautious than the model alone." if now != free
                  else "Audit flags did not change the allocation."}}
