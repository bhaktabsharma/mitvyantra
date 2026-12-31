<div align="center">

# Mitvyantra AI

**Leakage-safe creator performance intelligence & single-screen campaign planning engine.**

*One goal sentence in. One defensible, auditable influencer plan out — with 80% prediction intervals, strict temporal validation, and zero fabricated metrics.*

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-One--Screen%20UI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Dataset CC BY 4.0](https://img.shields.io/badge/Dataset-YouNiverse%20(CC%20BY%204.0)-2EA44F?style=for-the-badge)](https://zenodo.org/records/4650046)
[![Docker Ready](https://img.shields.io/badge/Docker-Ready-2496ED?style=for-the-badge&logo=docker&logoColor=white)](./Dockerfile)
[![Buy Me A Coffee](https://img.shields.io/badge/Buy%20Me%20A%20Coffee-FFDD00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=black)](https://www.buymeacoffee.com/bhaktabsharma)

</div>

---

## Overview

**Mitvyantra AI** is a decision-intelligence platform for influencer campaign planning. Instead of bloated analytics dashboards or manual creator-search workspaces, Mitvyantra takes a **single campaign goal sentence** and produces **one concrete, budget-aware creator plan** backed by calibrated statistical predictions.

The core philosophy is **rigorous honesty over hype**:
- **Relative, not vanity metrics:** *Influencer Intel* predicts each post's performance **against that creator's own usual baseline** (median log-views over strictly earlier dates), paired with an **80% prediction interval**.
- **LLMs explain, never invent:** The language model parses the user's goal and explains trade-offs in plain English — it **never** generates or hallucinates performance numbers.
- **Privacy & leakage protection:** Creator and post identifiers are salted-hashed (`SHA-256`) at ingest, and all train/validation/calibration/test splits are strictly chronological.

---

## System Architecture

```mermaid
flowchart LR
    A["YouNiverse Dataset"] --> B["Leakage-Safe Ingest<br/>(ml/ingest.py)"]
    B --> C["Influencer Intel<br/>(80% Interval Model)"]
    B --> D["Trend Scout"]
    B --> E["Auditor"]
    C --> F["Decision Engine<br/>(ml/engine.py)"]
    D --> F
    E --> F
    F --> G["FastAPI Server<br/>(app/server.py)"]
    G --> H["One-Screen Web App<br/>(web/index.html)"]
```

---

## Core Design Principles

1. **One goal, one plan:** One goal sentence leads to one actionable plan. No multi-page analytics dashboard or creator search workspace.
2. **Calibrated creator-relative predictions:** *Influencer Intel* predicts each post relative to the creator's usual performance with an **80% prediction range**.
3. **Four mandatory evaluation checks:**
   - Evaluate strictly on **later (out-of-time) posts**.
   - Benchmark against the **creator's recent average** and an **LLM guess**.
   - Measure **80% empirical interval coverage**.
   - Compare **realized results** of Mitvyantra's picks against the **most-followed creators** at the same budget and prices.
4. **Transparent trade-offs:** Every plan explicitly states **why** it was chosen, **what was given up**, and **what could prove it wrong** — and updates dynamically when predictions change.
5. **Post-hoc disclosure & anonymization:** Disclose any fields recorded after a post went live, and hide raw creator names/IDs.

---

## Platform Upgrades & Modules

| Module | What Was Built / Upgraded | Key Files |
| :--- | :--- | :--- |
| **Data Pipeline & Ingest** | Streamed YouNiverse sampler, salted SHA-256 creator/post anonymization, strictly causal `usual_log_views` baseline, chronological `train`/`valid`/`calib`/`test` splits, and unit tests. | `ml/sample_youniverse.py`, `ml/ingest.py`, `tests/test_ingest.py` |
| **Influencer Intel Model** | Log-view prediction model, out-of-time evaluation against baselines, and calibrated 80% prediction interval coverage (`intel.joblib`, `evaluation.json`). | `ml/train.py`, `tests/test_train.py` |
| **Agents & Decision Engine** | Trend Scout, Auditor, budget-constrained optimization, and strict conflict/exposure caps. | `ml/agents.py`, `ml/engine.py`, `tests/test_engine.py` |
| **Web App, API & Copilot** | FastAPI backend, single-screen UI, optional LLM intent/explanation layer (with keyword fallback), and synthetic demo generator. | `app/server.py`, `app/copilot.py`, `app/demo.py`, `web/index.html`, `tests/test_app.py` |
| **Backtesting & Benchmarks** | Follower-count strategy comparison, rolling 60-day out-of-time plan backtests, and zero-shot LLM guess benchmark. | `ml/followers.py`, `ml/plantest.py`, `ml/llm_baseline.py`, `tests/test_checks.py` |
| **PDF Report & Deployment** | Automated `report.pdf` generation, Docker containerization, and Render Blueprint configuration. | `ml/report.py`, `tests/test_report.py`, `Dockerfile`, `render.yaml`, `start.sh` |

---

## Repository Structure

```text
mitvyantra/
├── app/
│   ├── server.py              # FastAPI server serving API endpoints & single-screen UI
│   ├── copilot.py             # Goal parser & plain-English explainer (LLM or keyword fallback)
│   └── demo.py                # Synthetic demo dataset generator (data_demo/)
├── ml/
│   ├── sample_youniverse.py   # Stream & sample channels/videos from YouNiverse
│   ├── ingest.py              # Validate, anonymize, compute causal targets & time splits
│   ├── train.py               # Train Influencer Intel & compute 80% intervals
│   ├── agents.py              # Trend Scout & Auditor agents
│   ├── engine.py              # Budget & conflict-aware Decision Engine
│   ├── followers.py           # Follower-based baseline strategy
│   ├── plantest.py            # Rolling out-of-time plan backtester
│   ├── llm_baseline.py        # Zero-shot LLM guess benchmark
│   └── report.py              # Automated PDF report builder (report.pdf)
├── web/
│   └── index.html             # Single-screen web application
├── tests/                     # 19 unit & integration tests across all modules
├── DESIGN.md                  # Architecture & design decisions
├── DEMO_SCRIPT.md             # 2-minute demo walkthrough script
├── Dockerfile                 # Container image definition
├── render.yaml                # Render Blueprint deployment config
├── start.sh                   # Container startup script
├── requirements.txt           # Python dependencies
└── README.md
```

---

## Dataset & Known Limitations

Mitvyantra uses the **YouNiverse** dataset (Ribeiro & West, ICWSM 2021), licensed under **CC BY 4.0**:
- **Source:** [zenodo.org/records/4650046](https://zenodo.org/records/4650046)
- **Files:** `df_channels_en.tsv.gz` (~6 MB), `yt_metadata_en.jsonl.gz` (~13.6 GB), and `df_timeseries_en.tsv.gz` (~571 MB for follower checks) placed in `data/raw/`.

**Disclosed Limitations:**
- English-language channels only; dataset coverage ends in **2019**.
- View counts were recorded at **crawl time (Oct–Nov 2019)** rather than at a fixed post-age window; posts younger than `min_age_days` (default: 60 days) at crawl time are filtered out.
- No comment counts available; **views ≠ reach**.
- Prices are **simulated** (Rs 0.5 per usual view, minimum Rs 5,000); topics are keyword matches; trends describe the sampled channels only.
- In rolling plan backtests, the pool is limited to creators with ≥ 2 later posts (hindsight applied equally to every strategy), posts are ordinary uploads rather than paid sponsorships, and 60-day windows overlap.

---

## Quickstart & Usage

### 1. Environment Setup & Tests (Python 3.10+)

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest -q              # Expect: 19 passed
```

### 2. Data Pipeline & Model Training

```bash
python ml/sample_youniverse.py \
  --channels data/raw/df_channels_en.tsv.gz \
  --videos data/raw/yt_metadata_en.jsonl.gz

export ANON_SALT="a-long-random-secret"   # PowerShell: $env:ANON_SALT="..."
python ml/ingest.py                       # Writes data/processed/posts.csv & quality.json
python ml/train.py                        # Writes data/model/intel.joblib, evaluation.json, test_predictions.csv
```

### 3. Decision Engine

```bash
python -m ml.engine --budget 1000000
python -m ml.engine --budget 600000 --avoid giveaway
```

**Conflict Rule:** If the Auditor flags `"check"` or `"not enough data"`, the creator is valued at their **low estimate**, capped at **1 post** and **≤ 15% of budget**, and flagged creators share **≤ 30%** of total budget. Trends shift values by at most **20%**, and only when backtests beat `"no change"`.

### 4. One-Screen Web App

```bash
# Option A: Real data
uvicorn app.server:app

# Option B: Synthetic demo data (no YouNiverse download required)
python -m app.demo
DATA_DIR=data_demo uvicorn app.server:app   # PowerShell: $env:DATA_DIR="data_demo"; uvicorn app.server:app
```

Open `http://127.0.0.1:8000` in your browser.  
Optional: set `ANTHROPIC_API_KEY` (and `LLM_MODEL`) so an LLM parses intent and writes explanations; without a key, deterministic keyword rules are used and disclosed on-screen.

### 5. Validation & Baseline Checks

```bash
python -m ml.followers
python -m ml.plantest
python -m ml.llm_baseline      # Requires ANTHROPIC_API_KEY (makes ~10 API calls by default)
```

### 6. PDF Report & Deployment

```bash
python -m ml.report            # Generates report.pdf from your result files
docker build -t mitvyantra . && docker run -p 8000:8000 mitvyantra
```

**Render Deployment:** Push to GitHub and create a Blueprint from `render.yaml`. Because `data/` is gitignored, the public repo serves the synthetic demo automatically. For real-data deployments, use a private repository with `data/processed/posts.csv` and result JSONs (`git add -f`), and configure `ANTHROPIC_API_KEY` in the host's environment settings. See [DESIGN.md](./DESIGN.md) and [DEMO_SCRIPT.md](./DEMO_SCRIPT.md) for details.

---

## Support the Project

If you find **Mitvyantra AI** useful, consider buying me a coffee!

<a href="https://www.buymeacoffee.com/bhaktabsharma" target="_blank">
  <img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me A Coffee" height="45" />
</a>

---

## Author

**Bhakta Bahadur Sharma**
- GitHub: [@bhaktabsharma](https://github.com/bhaktabsharma)
- Portfolio: [bhaktabsharma.github.io/Portfolio](https://bhaktabsharma.github.io/Portfolio/)
- LinkedIn: [linkedin.com/in/bhaktabsharma](https://www.linkedin.com/in/bhaktabsharma/)
