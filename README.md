# Mitvyantra AI

Say your goal and budget in a sentence and get a creator spending plan you can question, change and approve. Built for EnCode 2027, "Spend It Right".

## Run it

Needs Python 3.11 to 3.13 and Node 22.

- Linux or macOS: `sh run.sh`
- Windows: `powershell -ExecutionPolicy Bypass -File run.ps1`

Open <http://127.0.0.1:8000>. Without `data/processed/posts.csv` you get generated demo data. It is labelled on screen and is not evidence.

Then try: `We want college students to notice our sunscreen, budget 10 lakh`, `why not C001?`, `cut the budget to 6 lakh`, `max 6 creators`, `undo`.

## What it does

- Predicts each creator's views against their own usual level, with a range meant to hold 8 posts in 10.
- Splits the budget with integer programming, within limits you can see (see [DESIGN.md](./DESIGN.md)).
- Shows what each agent changed, where they disagree, and what would prove each pick wrong.
- Works without a language model. With one, code still fills in every number.

## Limits

- No real-data results are committed yet.
- The source data (YouNiverse) dates from 2019. Creator prices are simulated.
- Evaluation is retrospective. There is no prospective test and no sponsorship or return-on-spend result.
- The total range for a plan is not backtested.
- One shared password and no user accounts. Rate limits are per process and in memory.

## Reproduce `results/`

Download `df_channels_en.tsv.gz` (about 6 MB), `yt_metadata_en.jsonl.gz` (13.6 GB) and `df_timeseries_en.tsv.gz` (571 MB) from <https://zenodo.org/records/4650046> into `data/raw/`, or run `sh scripts/fetch_data.sh` (Linux or WSL), which resumes and verifies checksums. After `run.sh` has created `.venv`:

```bash
. .venv/bin/activate
export ANON_SALT="a-private-secret-of-16-or-more-characters"
python -m ml.results
```

Use the same salt, `--categories` and `--n-channels` to repeat a run. `python -m ml.report` writes `report.pdf`. The language model baseline is paid, runs only when `ANTHROPIC_API_KEY` is set, and can differ between runs.

## Checks

```bash
pip install ruff
ruff check . && pytest -q
cd frontend && npm test && npm run build
```

## Settings

| Name | Effect | Default |
|---|---|---|
| `APP_PASSWORD` | Require user `judge` and this password (except `/api/health`). 12 or more characters when an API key is set | open |
| `ALLOW_OPEN_LLM=1` | Allow an API key without a password, for local use only | off |
| `ANTHROPIC_API_KEY`, `LLM_MODEL` | Message text and draft replies go to the model | text rules |
| `LLM_DAILY_CAP` | Model calls per day, up to two per message | `200` |
| `DATA_DIR` | Data folder | `data` |
| `DB_PATH` | SQLite file for plan settings, approvals and the call count | `data/app.db` |
| `SAVE_APPROVALS=1` | Also write approved plans to files (at most 200) | off |

## Deploy

```bash
docker build -t mitvyantra . && docker run -p 8000:8000 mitvyantra
```

On Render, create a Blueprint from [render.yaml](./render.yaml). Without a persistent disk, saved history, approvals and the call count can be lost on redeploy. Without real data the container serves the demo. Use `/api/health` for health checks, and load only model files you trained yourself.

## Licences

- **Code:** MIT ([LICENSE](./LICENSE)) — confirm competition ownership terms before reuse.
- **Data:** YouNiverse CC BY 4.0 ([DATA_LICENSE.md](./DATA_LICENSE.md)).

---

## Author

**Bhakta Sharma**
- GitHub: [@bhaktabsharma](https://github.com/bhaktabsharma)
- Portfolio: [bhaktabsharma.github.io/Portfolio](https://bhaktabsharma.github.io/Portfolio/)
- LinkedIn: [linkedin.com/in/bhaktabsharma](https://www.linkedin.com/in/bhaktabsharma/)
