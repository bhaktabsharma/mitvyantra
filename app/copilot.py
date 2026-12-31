"""Turn the manager's words into plan settings. Figures never come from the language model."""
import json, logging, os, re
from ml.agents import TOPICS

UNITS = {"lakh": 1e5, "lakhs": 1e5, "lac": 1e5, "lacs": 1e5, "l": 1e5,
         "crore": 1e7, "crores": 1e7, "cr": 1e7, "k": 1e3}
MONEY = re.compile(r"(₹|\brs\.?|\binr)?\s*(\d[\d,]*(?:\.\d+)?)\s*(lakhs?|lacs?|crores?|cr|l|k)?\b", re.I)
HELP = 'Try "Why not C003?", "Remove C002", "Avoid giveaway" or "Cut the budget to ₹6,00,000".'

def money(text):
    for currency, number, unit in MONEY.findall(text):
        if currency or unit:
            return float(number.replace(",", "")) * UNITS.get(unit.lower(), 1)
    return None

def inr(x):
    s = str(int(round(x)))
    head = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", s[:-3])
    return "₹" + (head + "," if head else "") + s[-3:]

def parse(text):
    t = text.lower()
    ids = re.findall(r"\bc\d{3,}\b", t)
    wanted = re.sub(r"\bavoid\s+\w[\w-]*", "", t)
    topics = [n for n, p in TOPICS.items() if re.search(p, wanted)]
    if "sunscreen" in topics and "skincare" not in topics:
        topics.append("skincare")
    action = "update"
    if ids and "why" in t:
        action = "why"
    elif ids and re.search(r"\b(remove|drop|exclude)\b", t):
        action = "remove"
    return {"action": action, "topics": topics, "creator": ids[0].upper() if ids else None,
            "avoid": re.findall(r"\bavoid\s+(\w[\w-]*)", t)}

def understand(text):
    """Rules by default; a language model improves intent and topics when a key is set."""
    base = parse(text)
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return base, "rules"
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
        base["avoid"] = sorted(set(base["avoid"]) | {str(w).lower() for w in out.get("avoid", [])})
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

    if not new["budget"]:
        return answer("What is the total budget?")
    if not new["brand"]:
        return answer(f"Which product or audience is this for? I can match: {', '.join(TOPICS)}.")
    if new == old:
        return answer(f"I did not find a change to make. {HELP}")
    plan = planner(new)
    text = f"Plan uses {inr(plan['spent'])} of {inr(plan['budget'])}."
    if previous:
        before = {x["creator"] for x in previous["picks"]}
        after = {x["creator"] for x in plan["picks"]}
        change = plan["rough_total_views"] - previous["rough_total_views"]
        text += (f" Added: {', '.join(sorted(after - before)) or 'none'}. Given up: "
                 f"{', '.join(sorted(before - after)) or 'none'}. Rough total views: {change:+,}.")
    return answer(text, plan)
