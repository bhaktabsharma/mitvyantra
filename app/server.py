"""API and web page. Run: uvicorn app.server:app"""
import base64
import json
import logging
import os
import re
import secrets
import time
from collections import deque
from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path
from typing import Annotated
import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from app.copilot import respond
from ml.agents import MIN_CREATORS, TOPICS, coverage
from ml.disclosures import EVALUATION, SCOPE
from ml.engine import run, scenarios
from ml.synthetic import is_synthetic
from ml.train import check_model

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("DATA_DIR", ROOT / "data"))

@asynccontextmanager
async def lifespan(_):
    if (os.environ.get("ANTHROPIC_API_KEY") and len(os.environ.get("APP_PASSWORD", "")) < 12
            and os.environ.get("ALLOW_OPEN_LLM") != "1"):
        raise RuntimeError("ANTHROPIC_API_KEY is set: set APP_PASSWORD (12+ characters), "
                           "or ALLOW_OPEN_LLM=1 for local use only")
    yield

app = FastAPI(title="Mitvyantra AI", lifespan=lifespan)

Word = Annotated[str, Field(min_length=1, max_length=40)]

class State(BaseModel):
    budget: float | None = Field(None, gt=0, le=1e9)
    brand: list[Word] = Field([], max_length=10)
    avoid: list[Word] = Field([], max_length=20)
    exclude: list[Word] = Field([], max_length=200)
    include: list[Word] = Field([], max_length=20)
    max_creators: int = Field(10, ge=1, le=50)

class Message(BaseModel):
    message: str = Field(min_length=1, max_length=500)
    state: State = State()

@lru_cache
def load():  # load only model files you trained yourself
    return (pd.read_csv(DATA / "processed" / "posts.csv"),
            check_model(joblib.load(DATA / "model" / "intel.joblib")))

def _plan(s, solve=run):
    try:
        posts, model = load()
    except FileNotFoundError:
        raise HTTPException(503, "No model yet. Run ingest and train first.") from None
    except ValueError as error:
        raise HTTPException(503, str(error)) from None
    terms = [b for b in s["brand"] if re.fullmatch(r"\w[\w -]{1,39}", b)]
    as_of = pd.Timestamp(posts.loc[posts.split == "test", "upload_date"].min())
    counts = coverage(posts, as_of, [t for t in terms if t not in TOPICS])
    brand = [t for t in terms if t in TOPICS or counts[t] >= MIN_CREATORS]
    if not brand:
        raise HTTPException(422, f"This data has too few posts about {', '.join(s['brand'])} to plan.")
    try:
        plan = solve(posts, model, s["budget"], brand, s["avoid"], exclude=s["exclude"], include=s.get("include", []),
                     max_creators=s.get("max_creators", 10))
        return {**plan, "uncovered": [t for t in terms if t not in brand], "synthetic": is_synthetic(DATA), "notice": f"{EVALUATION} {SCOPE}"}
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    except RuntimeError:
        logging.exception("Optimiser failed")
        raise HTTPException(500, "The optimiser could not produce a verified plan.") from None

@lru_cache(maxsize=64)
def cached(key):
    return _plan(json.loads(key))

def planner(s):
    return cached(json.dumps(s, sort_keys=True))

hits = {}  # client -> recent POST times; "*" is everyone

fails = {}  # client -> recent wrong-password times

def blocked(client):
    now = time.monotonic()
    if len(hits) > 1000:
        hits.clear()
    queues = [(hits.setdefault(client, deque()), 30), (hits.setdefault("*", deque()), 120)]
    for queue, _ in queues:
        while queue and now - queue[0] > 60:
            queue.popleft()
    if any(len(queue) >= most for queue, most in queues):
        return True
    for queue, _ in queues:
        queue.append(now)
    return False

@app.middleware("http")
async def guard(request, call_next):
    password = os.environ.get("APP_PASSWORD")
    client = request.client.host if request.client else "unknown"
    if password and request.url.path != "/api/health":
        expected = b"Basic " + base64.b64encode(f"judge:{password}".encode())
        if len(fails) > 1000:
            fails.clear()
        now, queue = time.monotonic(), fails.setdefault(client, deque())
        while queue and now - queue[0] > 60:
            queue.popleft()
        if len(queue) >= 10:
            return JSONResponse({"detail": "Too many wrong passwords. Wait a minute."}, 429)
        given = request.headers.get("authorization", "")
        if not secrets.compare_digest(given.encode(), expected):
            if given:
                queue.append(now)
            return Response(status_code=401, headers={"WWW-Authenticate": "Basic"})
    if request.method == "POST":
        size = request.headers.get("content-length", "")
        if not size.isdigit() or int(size) > 20_000:
            return JSONResponse({"detail": "Request too large"}, 413)
        if blocked(client):
            return JSONResponse({"detail": "Too many requests. Wait a minute."}, 429)
    return await call_next(request)

@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    response.headers.update({"X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer"})
    return response


@app.get("/api/evidence")
def evidence():
    def read(*parts):
        f = DATA.joinpath(*parts)
        return json.loads(f.read_text()) if f.exists() else None
    llm = read("model", "llm_baseline.json")
    if llm:
        llm.pop("guesses", None)
    return {"demo": is_synthetic(DATA), "data": read("processed", "quality.json"),
            "model": read("model", "evaluation.json"),
            "plan_test": read("model", "plan_test.json"), "language_model": llm}

@app.get("/")
def page():
    built = ROOT / "frontend" / "dist" / "index.html"  # the React UI, if it was built
    return FileResponse(built if built.is_file() else ROOT / "web" / "index.html")

@app.get("/classic")
def classic():
    return FileResponse(ROOT / "web" / "index.html")

@app.get("/api/health")
def health():
    try:
        load()
        ready = True
    except (FileNotFoundError, ValueError):
        ready = False
    return {"ok": True, "model_ready": ready, "topics": list(TOPICS), "demo": is_synthetic(DATA), "notice": f"{EVALUATION} {SCOPE}"}

@app.post("/api/chat")
def chat(body: Message):
    return respond(body.message, body.state.model_dump(), planner)

@app.post("/api/plan")
def build_plan(state: State):
    if not (state.budget and state.brand):
        raise HTTPException(422, "Set a budget and at least one topic")
    return planner(state.model_dump())

@app.post("/api/scenarios")
def compare(state: State):
    if not (state.budget and state.brand):
        raise HTTPException(422, "Set a budget and at least one topic")
    return _plan(state.model_dump(), scenarios)

@app.post("/api/approve")
def approve(state: State):
    if not (state.budget and state.brand):
        raise HTTPException(422, "There is no plan to approve")
    plan = {**planner(state.model_dump()), "settings": state.model_dump(),
            "approved_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    name = None
    if os.environ.get("SAVE_APPROVALS") == "1":  # off by default: no public file writes
        folder = DATA / "approved"
        folder.mkdir(parents=True, exist_ok=True)
        if len(list(folder.glob("plan-*.json"))) >= 200:
            raise HTTPException(429, "The approvals folder is full")
        name = f"plan-{time.time_ns()}.json"
        (folder / name).write_text(json.dumps(plan, indent=2))
    return {"saved": name is not None, "file": name, "plan": plan}

if (ROOT / "frontend" / "dist").is_dir():  # React UI, built by npm run build
    app.mount("/app", StaticFiles(directory=ROOT / "frontend" / "dist", html=True), name="ui")
