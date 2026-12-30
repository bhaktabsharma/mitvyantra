<div align="center">

# Mitvyantra AI

**Leakage-safe creator performance intelligence & single-screen campaign planning engine.**

*One goal sentence in. One defensible, auditable influencer plan out — with 80% prediction intervals, strict temporal validation, and zero fabricated metrics.*

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Hackathon](https://img.shields.io/badge/Hackathon-Day%201%20%E2%80%A2%2015--Day%20Sprint-8A2BE2?style=for-the-badge)](https://github.com/bhaktabsharma/mitvyantra)
[![Dataset CC BY 4.0](https://img.shields.io/badge/Dataset-YouNiverse%20(CC%20BY%204.0)-2EA44F?style=for-the-badge)](https://zenodo.org/records/4650046)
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
    C --> F["Decision Engine"]
    D --> F
    E --> F
    F --> G["API"]
    G --> H["One-Screen Web App"]
```

---

## Core Design Rules

1. **One goal, one plan:** One goal sentence leads to one actionable plan. No multi-page analytics dashboard or creator search workspace.
2. **Calibrated creator-relative predictions:** *Influencer Intel* predicts each post relative to the creator's usual performance with an **80% prediction range**.
3. **Four mandatory evaluation checks:**
   - Evaluate strictly on **later (out-of-time) posts**.
   - Benchmark against the **creator's recent average** and an **LLM guess**.
   - Measure **80% empirical interval coverage**.
   - Compare **realized results** of Mitvyantra's picks against the **most-followed creators** at the same budget and prices.
4. **Transparent trade-offs:** Every plan explicitly states **why** it was chosen, **what was given up**, and **what could prove it wrong** — and updates dynamically when predictions change.
5. **Post-hoc disclosure & anonymization:** Disclose any fields recorded after a post went live, and hide raw creator names/IDs.
6. **15-Day Hackathon Deliverables:** GitHub repository, live prototype, PDF report (max 5 pages), and 2-minute demo video.

---

## Hackathon Progress Log

| Day | Milestone | Key Deliverables | Status |
| :--- | :--- | :--- | :---: |
| **Day 1** | **Data Pipeline & Leakage-Safe Ingest** | Streamed YouNiverse sampler, salted SHA-256 creator/post anonymization, strictly causal `usual_log_views` baseline, chronological `train`/`valid`/`calib`/`test` splits, and 5 unit tests. | ✅ Done |
| **Day 2+** | *Upcoming* | Model training (Influencer Intel + 80% conformal/quantile intervals), Trend Scout, Auditor, Decision Engine, API, and One-Screen UI. | ⏳ Planned |

---

## Repository Structure

```text
mitvyantra/
├── ml/
│   ├── sample_youniverse.py   # Stream & sample channels/videos from YouNiverse
│   └── ingest.py              # Validate, anonymize, compute causal targets & time splits
├── tests/
│   └── test_ingest.py         # 5 unit tests verifying leakage-safety & chronological splits
├── requirements.txt           # Python dependencies (pandas, numpy, pytest)
├── .gitignore                 # Excludes raw/processed data, .env, __pycache__
└── README.md
```

---

## Dataset & Known Limitations

Mitvyantra uses the **YouNiverse** dataset (Ribeiro & West, ICWSM 2021), licensed under **CC BY 4.0**:
- **Source:** [zenodo.org/records/4650046](https://zenodo.org/records/4650046)
- **Files:** `df_channels_en.tsv.gz` (~6 MB) and `yt_metadata_en.jsonl.gz` (~13.6 GB) placed in `data/raw/`.

**Disclosed Limitations:**
- English-language channels only; dataset coverage ends in **2019**.
- View counts were recorded at **crawl time (Oct–Nov 2019)** rather than at a fixed post-age window, so historical view counts reflect cumulative views at crawl rather than exact day-of-post knowledge. Posts younger than `min_age_days` (default: 60 days) at crawl time are filtered out.
- No comment counts available; **views ≠ reach**.

---

## Quickstart

### 1. Environment Setup (Python 3.10+)

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Run Unit Tests

```bash
python -m pytest -q              # Expect: 5 passed
```

The test suite verifies:
- Raw `channel_id` and `display_id` are stripped and hashed.
- Future post views never leak into earlier `usual_log_views`.
- Same-day posts are excluded from a creator's prior history.
- `train`, `valid`, `calib`, and `test` splits are strictly chronological.
- Posts newer than 60 days at crawl time are filtered out.

### 3. Sample & Ingest YouNiverse Data

```bash
# Sample a seeded subset of channels from the raw YouNiverse dump
python ml/sample_youniverse.py \
  --channels data/raw/df_channels_en.tsv.gz \
  --videos data/raw/yt_metadata_en.jsonl.gz

# Set a secret salt for creator/post anonymization
export ANON_SALT="a-long-random-secret"   # PowerShell: $env:ANON_SALT="..."

# Run the leakage-safe ingest pipeline
python ml/ingest.py
```

**Outputs:**
- `data/processed/posts.csv` — Anonymized, time-split dataset with `usual_log_views` and `target`.
- `data/processed/quality.json` — Ingestion audit report (row counts, missingness, duplicates, filtered new posts, split counts, and raw SHA-256).

> **Note:** Never commit `data/` or `.env` to version control.

---

## Support the Project

If you find **Mitvyantra AI** useful or want to support this 15-day hackathon build, consider buying me a coffee!

<a href="https://www.buymeacoffee.com/bhaktabsharma" target="_blank">
  <img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me A Coffee" height="45" />
</a>

---

## Author

**Bhakta Bahadur Sharma**
- GitHub: [@bhaktabsharma](https://github.com/bhaktabsharma)
- Portfolio: [bhaktabsharma.github.io/Portfolio](https://bhaktabsharma.github.io/Portfolio/)
- LinkedIn: [linkedin.com/in/bhaktabsharma](https://www.linkedin.com/in/bhaktabsharma/)
