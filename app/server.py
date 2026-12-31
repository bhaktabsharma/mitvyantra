"""API and web page. Run: uvicorn app.server:app"""
import json, os, time
from collections import deque
from functools import lru_cache
from pathlib import Path
import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field
from app.copilot import respond
from ml.agents import TOPICS
from ml.disclosures import EVALUATION, SCOPE
from ml.engine import run
from ml.synthetic import is_synthetic

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("DATA_DIR", ROOT / "data"))
app = FastAPI(title="Mitvyantra AI")

class State(BaseModel):
    budget: float | None = Field(None, gt=0, le=1e9)
    brand: list[str] = Field([], max_length=10)
    avoid: list[str] = Field([], max_length=20)
    exclude: list[str] = Field([], max_length=200)

class Message(BaseModel):
    message: str = Field(min_length=1, max_length=500)
    state: State = State()

@lru_cache
def load():  # load only model files you trained yourself
    return (pd.read_csv(DATA / "processed" / "posts.csv"),
            joblib.load(DATA / "model" / "intel.joblib"))

def _plan(s):
    try:
        posts, model = load()
    except FileNotFoundError:
        raise HTTPException(503, "No model yet. Run ingest and train first.")
    brand = [b for b in s["brand"] if b in TOPICS]
    if not brand:
        raise HTTPException(422, "Unknown brand topic")
    try:
        plan = run(posts, model, s["budget"], brand, s["avoid"], exclude=s["exclude"])
        return {**plan, "synthetic": is_synthetic(DATA), "notice": f"{EVALUATION} {SCOPE}"}
    except ValueError as error:
        raise HTTPException(422, str(error))

@lru_cache(maxsize=64)
def cached(key):
    return _plan(json.loads(key))

def planner(s):
    return cached(json.dumps(s, sort_keys=True))

hits = deque()

@app.middleware("http")
async def limit(request, call_next):  # one shared limit, to protect a paid API key
    if request.method == "POST":
        now = time.monotonic()
        while hits and now - hits[0] > 60:
            hits.popleft()
        if len(hits) >= 60:
            return JSONResponse({"detail": "Too many requests. Wait a minute."}, 429)
        hits.append(now)
    return await call_next(request)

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
    return FileResponse(ROOT / "web" / "index.html")

@app.get("/api/health")
def health():
    return {"ok": True, "demo": is_synthetic(DATA), "notice": f"{EVALUATION} {SCOPE}"}

@app.post("/api/chat")
def chat(body: Message):
    return respond(body.message, body.state.model_dump(), planner)

@app.post("/api/approve")
def approve(state: State):
    if not (state.budget and state.brand):
        raise HTTPException(422, "There is no plan to approve")
    plan = {**planner(state.model_dump()), "settings": state.model_dump(),
            "approved_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    folder = DATA / "approved"
    folder.mkdir(parents=True, exist_ok=True)
    name = f"plan-{time.time_ns()}.json"
    (folder / name).write_text(json.dumps(plan, indent=2))
    return {"file": name}
