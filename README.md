# MITVYANTRA

A campaign planning co-pilot for the EnCode 2027 "Spend It Right" challenge. A manager states a goal
and budget; a trained model, a trend forecast and an audit produce a plan that can be questioned,
changed and approved.

**Scope of the evidence:** evaluation is retrospective, not prospective (see `DESIGN.md`). Views are
from ordinary uploads, not sponsorship results or ROI. Creator prices are simulated.

## Quickstart (synthetic demo, Python 3.10-3.13)
    python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    python -m app.demo
    DATA_DIR=data_demo uvicorn app.server:app            # PowerShell: $env:DATA_DIR="data_demo"; uvicorn app.server:app
Open http://127.0.0.1:8000. Demo screens and PDFs are labelled synthetic and are not evidence.

## Real data
Put `df_channels_en.tsv.gz`, `yt_metadata_en.jsonl.gz` (large, over 10 GB) and `df_timeseries_en.tsv.gz`
from https://zenodo.org/records/4650046 in `data/raw/`.

    export ANON_SALT="at-least-16-random-characters"      # keep secret; same value for every step
    python -m ml.sample_youniverse --channels data/raw/df_channels_en.tsv.gz --videos data/raw/yt_metadata_en.jsonl.gz
    python -m ml.ingest
    python -m ml.train
    python -m ml.followers
    python -m ml.plantest
    python -m ml.llm_baseline      # optional paid API calls; needs ANTHROPIC_API_KEY
    python -m ml.report            # report.pdf
Pseudonyms use HMAC-SHA256. If you processed data with an older version, rerun from `ml.ingest`.

## Checks
    ruff check . && pytest -q

## Settings (environment variables)
| Name | Effect | Default |
|---|---|---|
| `APP_PASSWORD` | require user `judge` and this password (except health) | open |
| `ANTHROPIC_API_KEY`, `LLM_MODEL` | language model reads intent; the message text is sent to the API | keyword rules |
| `LLM_DAILY_CAP` | model calls per process per day | 200 |
| `SAVE_APPROVALS=1` | write approved plans to disk (at most 200) | off |
| `DATA_DIR` | data folder | `data` |

## Deployment
    docker build -t mitvyantra . && docker run -p 8000:8000 mitvyantra
On Render, create a Blueprint from `render.yaml` and set `APP_PASSWORD` whenever a paid key is set
(give judges the password). Without real data the container serves the synthetic demo. For real data,
use a private deploy repository containing `data/processed/posts.csv` and the result JSON files.

## Prototype limits
No user accounts, HTTPS comes from the host, rate limits are per process and in memory, and behind a
proxy clients may share one limit. Load only model files you trained yourself (they are pickles).

## Licences
Code: MIT (`LICENSE`); confirm the competition's ownership terms first. Data: `DATA_LICENSE.md`.
