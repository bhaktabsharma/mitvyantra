"""Turn the manager's words into plan settings. Figures never come from the language model."""
import json
import logging
import os
import re
import time
from ml.agents import TOPICS

UNITS = {"lakh": 1e5, "lakhs": 1e5, "lac": 1e5, "lacs": 1e5, "l": 1e5,
         "crore": 1e7, "crores": 1e7, "cr": 1e7, "k": 1e3}
MONEY = re.compile(r"(₹|\brs\.?|\binr)?\s*(\d[\d,]*(?:\.\d+)?)\s*(lakhs?|lacs?|crores?|cr|l|k)?\b(?!\s*(?:followers|subscribers|subs|views))", re.I)
FILLER = r"(?:(?:creators?|anyone|people|who|that|which|posts?|about|any|the|also|promot(?:e|es|ing)|talk(?:s|ing)?)\s+)"
STOP = ("cut|remove|drop|set|budget|keep|make|use|add|why|exclude|increase|reduce|lower|raise|spend|we|but|then|for|with|"
        "our|my|i|rs|inr|please|thanks|focus|target|it|is")
SEP = r"(?:\s*,\s*(?:(?:and|or)\s+)?|\s+(?:and|or)\s+|\s*&\s*)"
AVOID = rf"\bavoid\s+{FILLER}*(\w[\w-]*(?:{SEP}{FILLER}*+(?!(?:{STOP})\b)(?!\d)\w[\w-]*)*)"
HELP = 'Try "Why not C003?", "Remove C002", "Avoid giveaway" or "Cut the budget to ₹6,00,000".'

def money(text):
    budget = "budget" in text.lower()
    found = [(c, n, u.lower()) for c, n, u in MONEY.findall(text)]
    strong = [m for m in found if m[0] or m[2] not in ("", "k", "l")]
    weak = [m for m in found if budget and m[2] in ("k", "l")]  # "1 L" may be a litre
    for _, number, unit in strong + weak:
        return float(number.replace(",", "")) * UNITS.get(unit, 1)
    if budget:  # "cut the budget to 600000"
        bare = re.search(r"\b(\d{1,2}(?:,\d{2})*,\d{3}|\d{5,})\b", text)
        if bare:
            return float(bare[1].replace(",", ""))
    return None

def inr(x):
    s = str(int(round(x)))
    head = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", s[:-3])
    return "₹" + (head + "," if head else "") + s[-3:]

def avoided(t):
    words = []
    for found in re.findall(AVOID, t):
        for part in re.split(SEP, found):
            word = re.sub(f"^{FILLER}+", "", part)
            if len(word) <= 40 and word not in words:
                words.append(word)
    return words

def parse(text):
    t = text.lower()
    ids = re.findall(r"\bc\d{3,}\b", t)
    wanted = re.sub(AVOID, "", t)
    topics = [n for n, p in TOPICS.items() if re.search(p, wanted)]
    if "sunscreen" in topics and "skincare" not in topics:
        topics.append("skincare")
    action = "update"
    if ids and "why" in t:
        action = "why"
    elif ids and re.search(r"\b(remove|drop|exclude)\b", t):
        action = "remove"
    return {"action": action, "topics": topics, "creator": ids[0].upper() if ids else None,
            "avoid": avoided(t)}

llm_calls = {}  # date -> count

def understand(text):
    """Rules by default; a language model improves intent and topics when a key is set."""
    base = parse(text)
    today = time.strftime("%Y-%m-%d")
    try:
        cap = int(os.environ.get("LLM_DAILY_CAP", "200"))
    except ValueError:
        logging.warning("LLM_DAILY_CAP is not a number; the language model is off")
        cap = 0
    if not os.environ.get("ANTHROPIC_API_KEY") or llm_calls.get(today, 0) >= cap:
        return base, "rules"
    llm_calls[today] = llm_calls.get(today, 0) + 1
    try:
        import anthropic
        reply = anthropic.Anthropic(timeout=15).messages.create(
            model=os.environ.get("LLM_MODEL", "claude-haiku-5-5"), max_tokens=1000,
            system='Return only JSON: {"action":"why|remove|update","topics":[],"avoid":[],'
                   f'"creator":null}}. topics may only be from {list(TOPICS)}; include topics '
                   "the product and audience imply. avoid holds single words. No numbers.",
            messages=[{"role": "user", "content": text}])
        raw = "".join(b.text for b in reply.content if b.type == "text")
        out = json.loads(raw[raw.find("{"):raw.rfind("}") + 1])
        if out.get("action") in ("why", "remove", "update"):
            base["action"] = out["action"] if base["creator"] else "update"
        base["topics"] = [t for t in out.get("topics", []) if t in TOPICS] or base["topics"]
        extra = out.get("avoid") or []
        extra = extra.split(",") if isinstance(extra, str) else extra
        extra = [w.strip().lower() for w in extra if isinstance(w, str)] if isinstance(extra, list) else []
        base["avoid"] = sorted(set(base["avoid"]) | {w for w in extra if re.fullmatch(r"\w[\w -]{0,39}", w)})
        return base, "language model"
    except Exception as error:
        logging.warning("Language model unavailable: %s", type(error).__name__)
        return base, "rules"

def respond(message, state, planner):
    p, by = understand(message)
    old = {**state}
    new = {**state}
    ready = bool(old["budget"] and old["brand"])
    previous = planner(old) if ready else None

    def answer(reply, plan=None):
        return {"reply": reply, "state": new, "plan": plan, "understood_by": by}

    who = p["creator"]
    if not who and previous and re.search(r"\bwhy\b", message, re.I):
        left = "; ".join(f"{g['creator']} ({g['why']})" for g in previous["gave_up"][:2])
        return answer("I picked the most value per rupee: predicted views adjusted for topic "
                      f"fit, trend and audit. Left out: {left or 'no one'}. To ask about one "
                      "creator, use its ID, for example Why not C003?", previous)
    if who and p["action"] in ("why", "remove"):
        if not previous:
            return answer("Tell me the goal and budget first.")
        card = previous["creators"].get(who)
        if not card:
            return answer(f"There is no active creator {who} in this plan's data.")
        if p["action"] == "why":
            pick = next((x for x in previous["picks"] if x["creator"] == who), None)
            lead = (f"{who} is in the plan: {pick['posts']} post(s) for {inr(pick['cost'])}."
                    if pick else f"{who} is not in the plan: {previous['why_not'][who]}.")
            low, high = card["range_80"]
            return answer(f"{lead} Typical views per post {card['typical_views']:,} (80% range "
                          f"{low:,} to {high:,}), against a usual {card['usual_views']:,}. "
                          f"Simulated price {inr(card['price'])}. Audit: {card['audit']}.", previous)
        new["exclude"] = sorted(set(old["exclude"]) | {who})
    else:
        new["budget"] = money(message) or old["budget"]
        new["brand"] = p["topics"] or old["brand"]
        new["avoid"] = sorted(set(old["avoid"]) | set(p["avoid"]))

    if len(new["avoid"]) > 20:
        new.update(old)
        return answer("I can avoid at most 20 terms, so nothing changed.")
    if new["budget"] and not 0 < new["budget"] <= 1e9:
        new["budget"] = old["budget"]
        return answer("The budget must be above ₹0 and at most ₹100 crore.")
    if not new["budget"]:
        return answer("What is the total budget?")
    if not new["brand"]:
        return answer(f"Which product or audience is this for? I can match: {', '.join(TOPICS)}.")
    if new == old:
        return answer(f"I did not find a change to make. {HELP}")
    plan = planner(new)
    text = f"Plan uses {inr(plan['spent'])} of {inr(plan['budget'])}."
    if plan.get("solver") == "time limit":
        text += " The solver hit its time limit, so this may not be the best plan."
    if new["avoid"]:
        text += f" Avoiding: {', '.join(new['avoid'])}."
    if previous:
        before = {x["creator"] for x in previous["picks"]}
        after = {x["creator"] for x in plan["picks"]}
        change = plan["rough_total_views"] - previous["rough_total_views"]
        text += (f" Added: {', '.join(sorted(after - before)) or 'none'}. Given up: "
                 f"{', '.join(sorted(before - after)) or 'none'}. Change in rough total views: {change:+,}.")
    return answer(text, plan)
