"""Turn the manager's words into plan settings. Figures never come from the language model."""
import json
import logging
import os
import re
import time
from fastapi import HTTPException
from app.intent import PROMPT, Intent
from app.reply import PROMPT as REPLY_PROMPT, render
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
AMT = (r"(?:(?P<cur>₹|\brs\.?|\binr)\s*)?(?<!c)(?<![\d,])(?P<num>\d[\d,]*(?:\.\d+)?)"
       r"(?:\s*(?P<unit>lakhs?|lacs?|crores?|cr|l|k|percent)(?![a-z])|\s*(?P<pct>%))?")
CHANGES = [re.compile(p, re.I) for p in (
    rf"\b(?P<word>increase|raise|add|cut|reduce|lower|decrease|drop|trim|slash|shave)\b[^.;\d₹]*?\bby\s+{AMT}",
    rf"\b(?P<word>add)\s+(?:another\s+|an extra\s+)?{AMT}",
    rf"{AMT}\s+(?P<word>more|extra|less)\b",
    rf"\b(?P<word>cut|take|remove|reduce)\s+{AMT}\s+(?:from|off)\b",
    rf"\b(?P<word>bump|boost)\b(?:\s+(?:it|the budget|spend))?(?:\s+up)?\s+{AMT}",
    rf"{AMT}\s+(?P<word>badha|badhao|zyada|kam|ghata|ghatao)\b")]
RAISE = ("increase", "raise", "add", "more", "extra", "bump", "boost", "badha", "badhao", "zyada")
TWICE = re.compile(r"\b(double|halve)\b[^.;\d]*\b(?:budget|spend)\b", re.I)
VAGUE = re.compile(rf"\b(?:increase|raise|cut|reduce|lower|decrease)\b(?:\s+(?:the|our|my))?(?:\s+(?:budget|spend))?\s+{AMT}", re.I)
ASK = [VAGUE, re.compile(rf"\b(?:by|kam karo|badha do)\s+{AMT}", re.I)]
NO = r"(?:\bno|\bnot|\bwithout|\bskip|\bdon'?t (?:include|want|use)|\bdo not (?:include|want|use)|(?<!don't )(?<!do not )\b(?:exclude|remove|drop))"
CANNOT = {"creator_size": (r"subscribers?\b|\bsubs\b|followers?\b", "I cannot filter by creator size yet."),
          "engagement": (r"\bengagement\b", "I only predict views, not engagement, yet.")}
PRODUCT = (r"\b(?:we(?: are|'re)?|i am|i'm)\s+(?:now\s+)?(?:selling|sell|launching|launch|promoting)\s+(?:(?:a|an|the|our|my|new)\s+)*+"
           r"(?!(?:same|this|that|it|to|for|campaign|product)\b)([a-z][a-z-]*(?: (?!(?:for|to|with|and|in|on|budget)\b)[a-z][a-z-]*){0,2})"
           r"(?:\s+(?:for|to)\s+(?!(?:a|an|the)\b)([a-z][a-z-]{2,}))?")

def budget_change(text, budget):
    """(matched, new budget, question) for changes such as 'add 1 lakh' or 'cut by 20%'."""
    named = re.search(r"\b(budget|spend)", text, re.I)
    counted = re.search(r"views|followers|subs", text, re.I)
    if m := TWICE.search(text):
        return True, budget and float(round(budget * (2 if m[1].lower() == "double" else 0.5))), None

    def is_money(m):
        unit = (m["unit"] or m["pct"] or "").lower()
        return bool(named or m["cur"] or unit.startswith(("la", "cr")) or (unit == "k" and not counted))

    hits = [m for pattern in CHANGES for m in pattern.finditer(text) if is_money(m)]
    if len({m["word"].lower() in RAISE for m in hits}) > 1:
        return True, budget, "Those changes pull in opposite directions. Send one amount to add or cut."
    if not hits:
        if any(m and is_money(m) for m in (pattern.search(text) for pattern in ASK)):
            return True, budget, "Change the budget to that amount, or by that amount? Say it again with to, or with increase or cut by."
        return False, None, None
    if budget is None:
        return True, None, None
    m = hits[0]
    unit = (m["unit"] or m["pct"] or "").lower()
    amount = float(m["num"].replace(",", ""))
    amount = budget * amount / 100 if unit in ("%", "percent") else amount * UNITS.get(unit, 1)
    return True, float(round(budget + (1 if m["word"].lower() in RAISE else -1) * amount)), None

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
    dropped = [n for n, p in TOPICS.items()
               if re.search(rf"{NO}\s+(?:any\s+|the\s+)?(?:{p})|(?:{p})\w*\s+(?:nahi|mat)\b", t)]
    topics = [n for n in topics if n not in dropped]
    avoid = avoided(t) + re.findall(r"\b(?:no|without|skip)\s+(tutorial|review|routine|haul)s?\b", t)
    avoid += re.findall(r"\b([a-z]{3,})\s+wale\s+(?:creators?\s+)?(?:mat|nahi)\b", t)
    action = "update"
    if ids and re.search(r"why|\bky(?:u|on|un)\b", t):
        action = "why"
    elif ids and re.search(r"\b(remove|drop|exclude)\b|(?:don'?t|do not) (?:add|include)|\b(?:hata|nikal)", t):
        action = "remove"
    elif ids and re.search(r"\b(add|include)\b", t):
        action = "add"
    unsupported = [k for k, (pattern, _) in CANNOT.items() if re.search(pattern, t)]
    keywords, found = [], re.search(PRODUCT, t)
    if found and not any(re.search(x, found[1]) for x in TOPICS.values()):
        product, audience = found.groups()
        keywords = [product] + ([product.split()[0]] if " " in product else []) + ([audience] if audience else [])
        unsupported.append("product")
    return {"keywords": keywords, "unsupported": unsupported, "action": action, "topics": topics, "creator": ids[0].upper() if ids else None,
            "avoid": avoid, "dropped": dropped}

llm_calls = {}  # date -> count

def take_call():
    """Count one language model call against the daily cap."""
    today = time.strftime("%Y-%m-%d")
    try:
        cap = int(os.environ.get("LLM_DAILY_CAP", "200"))
    except ValueError:
        logging.warning("LLM_DAILY_CAP is not a number; the language model is off")
        cap = 0
    if not os.environ.get("ANTHROPIC_API_KEY") or llm_calls.get(today, 0) >= cap:
        return False
    llm_calls[today] = llm_calls.get(today, 0) + 1
    return True

def ask_model(system, content):
    import anthropic
    reply = anthropic.Anthropic(timeout=15).messages.create(
        model=os.environ.get("LLM_MODEL", "claude-haiku-5-5"), max_tokens=1000, system=system,
        messages=[{"role": "user", "content": content}])
    return "".join(b.text for b in reply.content if b.type == "text")

def phrase(message, draft, facts, ids):
    """The model's wording of the draft, or None to keep the template."""
    if not take_call():
        return None
    try:
        text = ask_model(REPLY_PROMPT, json.dumps({"manager": message, "draft": draft, "facts": facts}))
        return render(text.strip(), facts, ids)
    except Exception as error:
        logging.warning("Reply model unavailable: %s", type(error).__name__)
        return None

def understand(text):
    """Rules by default; a language model improves intent and topics when a key is set."""
    base = parse(text)
    if not take_call():
        return base, "rules"
    try:
        raw = ask_model(PROMPT, text)
        out = Intent.model_validate_json(raw[raw.find("{"):raw.rfind("}") + 1])
        if out.action:
            base["action"] = out.action if base["creator"] else "update"
        base["topics"] = out.topics or base["topics"]
        base["keywords"] = out.keywords[:5] or base["keywords"]
        for key in ("dropped", "avoid", "unsupported"):
            base[key] = sorted(set(base[key]) | set(getattr(out, key)))
        return base, "language model"
    except Exception as error:
        logging.warning("Language model unavailable: %s", type(error).__name__)
        return base, "rules"

def what_if(who, state, previous, planner):
    """Solve again with one creator forced in, and say what that costs."""
    try:
        forced = planner({**state, "include": sorted({*state.get("include", []), who})})
    except HTTPException as error:
        if error.status_code != 422:
            raise
        return error.detail
    before, after = ({x["creator"]: x for x in plan["picks"]} for plan in (previous, forced))
    lost = [f"{n} ({x['posts'] - after.get(n, {}).get('posts', 0)} post(s))" for n, x in before.items()
            if x["posts"] > after.get(n, {}).get("posts", 0)]
    gained = [n for n, x in after.items() if n != who and x["posts"] > before.get(n, {}).get("posts", 0)]
    extra = f", also adding posts for {', '.join(gained)}" if gained else ""
    change = forced["rough_total_views"] - previous["rough_total_views"]
    note = (" A higher total here is not a better plan: the optimiser also marks down flagged creators, "
            "weak topic fit and falling topics.") if change > 0 else ""
    return (f"Forced in, {who} gets {after[who]['posts']} post(s) for {inr(after[who]['cost'])}, replacing "
            f"{', '.join(lost) or 'nothing'}{extra}. Rough total views change: {change:+,}.{note} Say Add {who} to do it.")

def respond(message, state, planner):
    p, by = understand(message)
    old = {**state}
    new = {**state}
    ready = bool(old["budget"] and old["brand"])
    previous = planner(old) if ready else None

    notes = "".join(f" {CANNOT[k][1]}" for k in p["unsupported"] if k in CANNOT)

    def answer(reply, plan=None):
        return {"reply": reply + notes, "state": new, "plan": plan, "understood_by": by}

    who = p["creator"]
    if p["action"] in ("add", "remove") and len(set(re.findall(r"\bc\d{3,}\b", message.lower()))) > 1:
        notes += f" I only handled {who}; send the others one at a time."
    if not who and previous and re.search(r"\bwhy\b", message, re.I):
        left = "; ".join(f"{g['creator']} ({g['why']})" for g in previous["gave_up"][:2])
        return answer("I picked the most value per rupee: predicted views adjusted for topic "
                      f"fit, trend and audit. Left out: {left or 'no one'}. To ask about one "
                      "creator, use its ID, for example Why not C003?", previous)
    if who and p["action"] in ("why", "remove"):
        if not previous:
            return answer("Tell me the goal and budget first.")
        if p["action"] == "why" and who in old["exclude"]:
            return answer(f"You removed {who}. Say Add {who} to bring them back.", previous)
        card = previous["creators"].get(who)
        if not card:
            return answer(f"There is no active creator {who} in this plan's data.")
        if p["action"] == "why":
            pick = next((x for x in previous["picks"] if x["creator"] == who), None)
            lead = (f"{who} is in the plan: {pick['posts']} post(s) for {inr(pick['cost'])}."
                    if pick else f"{who} is not in the plan: {previous['why_not'][who]}.")
            low, high = card["range_80"]
            figures = {"typical": f"{card['typical_views']:,}", "low": f"{low:,}", "high": f"{high:,}",
                       "usual": f"{card['usual_views']:,}", "price": inr(card["price"])}
            if pick:
                figures.update(posts=str(pick["posts"]), cost=inr(pick["cost"]))
            facts = {f"{who}.{k}": v for k, v in figures.items()} | {"range_level": "80%"}
            draft = (f"{lead} Typical views per post {figures['typical']} (80% range {figures['low']} to {figures['high']}), "
                     f"against a usual {figures['usual']}. Simulated price {figures['price']}. Audit: {card['audit']}.")
            forced = "" if pick else " " + what_if(who, old, previous, planner)
            return answer((phrase(message, draft, facts, {who}) or draft) + forced, previous)
        new["exclude"] = sorted(set(old["exclude"]) | {who})
        new["include"] = [x for x in old.get("include", []) if x != who]
    else:
        if who and p["action"] == "add":
            new["include"] = sorted(set(old.get("include", [])) | {who})
            new["exclude"] = [x for x in old["exclude"] if x != who]
        m = re.search(r"\b(?:max(?:imum)?|at most|only|up to)\s+(\d{1,2})\s+creators?\b", message, re.I)
        if m and int(m[1]) and min(int(m[1]), 50) != old.get("max_creators", 10):
            new["max_creators"] = min(int(m[1]), 50)
        relative, changed, question = budget_change(message, old["budget"])
        if question:
            return answer(question, previous)
        new["budget"] = changed if relative else money(message) or old["budget"]
        wanted = p["topics"] or old["brand"]
        if p["topics"] and re.search(r"\b(also|too|as well|bhi)\b", message, re.I):
            wanted = old["brand"] + [t for t in p["topics"] if t not in old["brand"]]
        brand = [b for b in wanted if b not in p["dropped"]]
        switched = "product" in p["unsupported"] or bool(not old["brand"] and not p["topics"] and p["keywords"])
        cleared = " I cleared the old plan so it is not approved by mistake." if previous else ""
        if switched:
            brand, new["include"] = p["keywords"], []
            if not brand:
                new["brand"] = []
                return {**answer(f"I could not work out what to match for that product.{cleared}"), "clear": True}
        if p["dropped"] and not brand:
            notes += " That would leave no topic, so I kept the current ones."
        elif p["dropped"] and brand == old["brand"]:
            notes += f" {', '.join(p['dropped'])} is not a topic in this plan. Say Avoid to drop creators who posted about it."
        new["brand"] = brand or old["brand"]
        new["avoid"] = sorted(set(old["avoid"]) | set(p["avoid"]))

    if len(new["avoid"]) > 20:
        new.update(old)
        return answer("I can avoid at most 20 terms, so nothing changed.")
    if new["budget"] is not None and not 0 < new["budget"] <= 1e9:
        new["budget"] = old["budget"]
        return answer("The budget must be above ₹0 and at most ₹100 crore.")
    if not new["budget"]:
        return answer("What is the total budget?")
    if not new["brand"]:
        return answer(f"Which product or audience is this for? I can match: {', '.join(TOPICS)}.")
    if new == old:
        return answer(f"I did not find a change to make. {HELP}", previous)
    try:
        plan = planner(new)
    except HTTPException as error:
        if error.status_code != 422:
            raise
        if new["brand"] != old["brand"] and any(b not in TOPICS for b in new["brand"]):
            new["brand"] = []
            return {**answer(f"{error.detail}{' I cleared the old plan.' if previous else ''}"), "clear": True}
        new.clear()
        new.update(old)
        return answer(f"{error.detail} Nothing changed.", previous)
    lead, text = f"Plan uses {inr(plan['spent'])} of {inr(plan['budget'])}.", ""
    if plan.get("solver") == "time limit":
        text += " The solver hit its time limit, so this may not be the best plan."
    uncovered = plan.get("uncovered", [])
    words = [b for b in new["brand"] if b not in TOPICS and b not in uncovered]
    if words:
        text += f" Matched titles and tags on: {', '.join(words)}. Check these before approving."
    if uncovered:
        text += f" Too little data about: {', '.join(uncovered)}."
    if new.get("include"):
        text += f" Kept in at your request: {', '.join(new['include'])}."
    if new["avoid"]:
        text += f" Avoiding: {', '.join(new['avoid'])}."
    facts = {"spent": inr(plan["spent"]), "budget": inr(plan["budget"])}
    diff, ids = "", {x["creator"] for x in plan["picks"]}
    if previous:
        before = {x["creator"] for x in previous["picks"]}
        after = {x["creator"] for x in plan["picks"]}
        facts |= {"added": ", ".join(sorted(after - before)) or "none", "dropped": ", ".join(sorted(before - after)) or "none",
                  "views_change": f"{plan['rough_total_views'] - previous['rough_total_views']:+,}"}
        diff = f" Added: {facts['added']}. Given up: {facts['dropped']}. Change in rough total views: {facts['views_change']}."
        ids |= before
    written = phrase(message, lead + diff, facts, ids)
    return answer(lead + text + diff if written is None else written + text, plan)  # warnings stay word for word
