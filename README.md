<div align="center">

# Mitvyantra AI

**Leakage-safe creator performance intelligence & single-screen campaign planning engine.**

*Built for the EnCode 2027 "Spend It Right" challenge — one goal sentence in, one defensible, auditable influencer plan out, with 80% prediction intervals, date-based splits with retrospective evaluation, and zero fabricated metrics.*

[![Python 3.11–3.13](https://img.shields.io/badge/Python-3.11--3.13-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-One--Screen%20UI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![CI](https://img.shields.io/badge/CI-Ruff%20%2B%20Pytest-2088FF?style=for-the-badge&logo=github-actions&logoColor=white)](./.github/workflows/ci.yml)
[![Dataset CC BY 4.0](https://img.shields.io/badge/Dataset-YouNiverse%20(CC%20BY%204.0)-2EA44F?style=for-the-badge)](./DATA_LICENSE.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-black?style=for-the-badge)](./LICENSE)
[![Buy Me A Coffee](https://img.shields.io/badge/Buy%20Me%20A%20Coffee-FFDD00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=black)](https://www.buymeacoffee.com/bhaktabsharma)

</div>

---

## One command
Needs Python 3.11+ and Node 22.

- Linux or macOS: `sh run.sh`
- Windows: `powershell -ExecutionPolicy Bypass -File run.ps1`

The demo data is generated. Its topic trends are invented, and it plants one creator with a very low like rate and one with giveaway posts.

## Overview

**Mitvyantra AI** is a decision-intelligence co-pilot for influencer campaign planning. A manager states a goal and budget; a trained model, a trend forecast, and an audit engine produce a single concrete plan that can be questioned, changed, and approved.

The core philosophy is **rigorous honesty over hype**:
- **Relative, not vanity metrics:** *Influencer Intel* predicts each post's performance **against that creator's own usual baseline** (median log-views over strictly earlier dates), paired with an **80% prediction interval**.
- **LLMs explain, never invent:** The language model parses the user's goal and explains trade-offs in plain English — it **never** generates or hallucinates performance numbers.
- **Privacy & leakage protection:** Creator and post identifiers are pseudonymized with **HMAC-SHA256** at ingest, and all train/validation/calibration/test splits are strictly chronological.

> **Scope of Evidence:** Evaluation is retrospective, not prospective (see [DESIGN.md](./DESIGN.md)). Views are from ordinary uploads, not sponsorship results or ROI. Creator prices are simulated. Demo screens and PDFs are labelled synthetic and are not evidence.

---

## Platform Preview

| Campaign planning dashboard | Trends & audit dashboard |
| :---: | :---: |
| ![Mitvyantra campaign planning dashboard](./docs/dashboard-plan.png) | ![Mitvyantra trends and audit dashboard](./docs/dashboard-trends-audit.png) |

The React interface combines goal and budget inputs with an auditable campaign plan, creator analysis, trend forecasts, agent reasoning, and evidence views.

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

## Platform Upgrades & Modules

| Module | Capabilities & Recent Upgrades | Key Files |
| :--- | :--- | :--- |
| **Data Pipeline & Privacy** | Streamed YouNiverse sampler, **HMAC-SHA256** creator/post pseudonymization, strictly causal `usual_log_views` baseline, chronological splits, and synthetic fixture helpers. | `ml/sample_youniverse.py`, `ml/ingest.py`, `ml/synthetic.py`, `ml/disclosures.py` |
| **Influencer Intel Model** | Log-view prediction model, out-of-time evaluation against baselines, calibrated 80% prediction intervals (`intel.joblib`, `evaluation.json`), and strict model version checks. | `ml/train.py`, `tests/test_train.py` |
| **Agents & Decision Engine** | Trend Scout, Auditor (whole-word `avoid` matching), inspectable agent reasoning & conflict resolution panel, budget-constrained optimization, and strict conflict/exposure caps. | `ml/agents.py`, `ml/panel.py`, `ml/engine.py`, `tests/test_engine.py`, `tests/test_agents.py` |
| **Web App, API & Copilot** | FastAPI backend with HTTP Basic auth (`APP_PASSWORD`), wrong-password lockout, rate limiting, INR/lakh/crore & multi-term `avoid` parsing, optional LLM intent/explanation layer, synthetic demo generator, and React UI (`/app` with Plan, Creators, Trends & Audit, Agents, and Evidence views). | `app/server.py`, `app/copilot.py`, `app/demo.py`, `web/index.html`, `frontend/` |
| **Backtesting & Benchmarks** | Follower-count strategy comparison, rolling 60-day out-of-time plan backtests, and zero-shot LLM guess benchmark. | `ml/followers.py`, `ml/plantest.py`, `ml/llm_baseline.py` |
| **Report, CI & Deployment** | Automated `report.pdf` generation, GitHub Actions CI (`ruff` + `pytest` across Python 3.11–3.13), Docker containerization (`python -m ml.train` startup), and Render Blueprint config. | `ml/report.py`, `.github/workflows/ci.yml`, `pyproject.toml`, `Dockerfile`, `render.yaml`, `start.sh` |

---

## Quickstart (Synthetic Demo, Python 3.11–3.13)

### Linux / macOS (`bash` / `zsh`)

```bash
git clone https://github.com/bhaktabsharma/mitvyantra.git && cd mitvyantra
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m app.demo
DATA_DIR=data_demo uvicorn app.server:app --host 0.0.0.0 --port 8000
```

> **Ubuntu / Debian:** If `venv` is not installed, run `sudo apt-get update && sudo apt-get install -y python3-venv` first.

### Windows (PowerShell)

```powershell
git clone https://github.com/bhaktabsharma/mitvyantra.git; cd mitvyantra
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m app.demo
$env:DATA_DIR="data_demo"; uvicorn app.server:app
```

Open `http://127.0.0.1:8000` in your browser. Demo screens and PDFs are labelled synthetic and are not evidence.

### React UI (`/`, `/app`, Node 22)

When built, the React UI (with **Plan**, **Creators**, **Trends & Audit**, **Agents**, and **Evidence** views) is served at `/` and `/app` (`http://127.0.0.1:8000/`), while the classic single-file UI remains available at `/classic`. To build it locally (Docker builds it automatically):

```bash
cd frontend && npm ci && npm run build
```

---

## Real Data Pipeline

Download `df_channels_en.tsv.gz` (~6 MB), `yt_metadata_en.jsonl.gz` (~13.6 GB), and `df_timeseries_en.tsv.gz` (~571 MB) from [zenodo.org/records/4650046](https://zenodo.org/records/4650046) into `data/raw/`.

```bash
export ANON_SALT="at-least-16-random-characters"   # keep secret; same value for every step
python -m ml.sample_youniverse --channels data/raw/df_channels_en.tsv.gz --videos data/raw/yt_metadata_en.jsonl.gz
python -m ml.ingest
python -m ml.train
python -m ml.followers
python -m ml.plantest
python -m ml.llm_baseline      # optional paid API calls; needs ANTHROPIC_API_KEY
python -m ml.report            # generates report.pdf
```

> **Note:** Model files from an earlier version are refused; rerun `python -m ml.train`. Pseudonyms use **HMAC-SHA256** — if you processed data with an older version, rerun from `ml.ingest`.

---

## Checks & CI

```bash
ruff check . && pytest -q
```

GitHub Actions CI runs `ruff` and `pytest` across Python `3.11`, `3.12`, and `3.13` (see [.github/workflows/ci.yml](./.github/workflows/ci.yml) and [pyproject.toml](./pyproject.toml)).

---

## Settings (Environment Variables)

| Name | Effect | Default |
| :--- | :--- | :--- |
| `APP_PASSWORD` | Require user `judge` and this password (except health); required (12+ chars) when an API key is set | open |
| `ALLOW_OPEN_LLM=1` | Skip the `APP_PASSWORD` requirement for local use only | off |
| `ANTHROPIC_API_KEY`, `LLM_MODEL` | Language model reads intent; message text is sent to the API | keyword rules |
| `LLM_DAILY_CAP` | Model calls per process per day | `200` |
| `SAVE_APPROVALS=1` | Write approved plans to disk (at most 200) | off |
| `DATA_DIR` | Data folder | `data` |

---

## Deployment & Prototype Limits

### Linux Server (Direct)

```bash
chmod +x start.sh
PORT=8000 ./start.sh
```

### Docker (Linux / macOS / Windows)

```bash
docker build -t mitvyantra .
docker run -d -p 8000:8000 --name mitvyantra mitvyantra
```

With authentication and an LLM key enabled:

```bash
docker run -d -p 8000:8000 \
  -e APP_PASSWORD="your-strong-password" \
  -e ANTHROPIC_API_KEY="sk-ant-..." \
  --name mitvyantra mitvyantra
```

- **Render:** Create a Blueprint from [render.yaml](./render.yaml) and set `APP_PASSWORD` whenever a paid API key is set (share the password with judges). Without real data, the container serves the synthetic demo. For real data, use a private deploy repository containing `data/processed/posts.csv` and the result JSON files.
- **Prototype limits:** No user accounts, HTTPS comes from the host, rate limits and password lockouts are per-process and in memory (behind a proxy, clients may share one limit). Load only model files you trained yourself.

---

## Licences

- **Code:** MIT ([LICENSE](./LICENSE)) — confirm competition ownership terms before reuse.
- **Data:** YouNiverse CC BY 4.0 ([DATA_LICENSE.md](./DATA_LICENSE.md)).

---

## Support the Project

If you find **Mitvyantra AI** useful, consider buying me a coffee!

<a href="https://www.buymeacoffee.com/bhaktabsharma" target="_blank">
  <img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me A Coffee" height="45" />
</a>

---

## Author

**Bhakta Sharma**
- GitHub: [@bhaktabsharma](https://github.com/bhaktabsharma)
- Portfolio: [bhaktabsharma.github.io/Portfolio](https://bhaktabsharma.github.io/Portfolio/)
- LinkedIn: [linkedin.com/in/bhaktabsharma](https://www.linkedin.com/in/bhaktabsharma/)

## Reproduce `results/`

Put `df_channels_en.tsv.gz`, `yt_metadata_en.jsonl.gz` and `df_timeseries_en.tsv.gz` in `data/raw/`, set the ingest salt, then run `python -m ml.results`.
Use the same salt and `--categories` / `--n-channels` to repeat a run. The language model baseline runs only when `ANTHROPIC_API_KEY` is set, and its numbers can differ between runs.
