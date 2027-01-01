# System design

```mermaid
flowchart LR
  D[YouNiverse posts] --> I[Ingest: validate, hash IDs, split by date]
  I --> M[Influencer Intel: trained model, 80% range]
  I --> T[Trend Scout]
  I --> A[Campaign Auditor]
  M --> E[Decision engine: integer programming]
  T --> E
  A --> E
  G[Manager's words] --> C[Copilot: rules or language model] --> E
  E --> W[FastAPI and one web page]
```

- Figures come from data, the model, the manager or labelled simulations, never from a language model.
- Conflicts: unclear audit results lower the value used and cap the spend. Trends are bounded.
- The server is stateless apart from caches and approved plans, which are files.
- Security: input limits, one shared rate limit, no secrets in code. There is no login, and
  approved plans are lost on hosts without persistent disks.
- One HTML page replaces the planned React app; PostgreSQL is not needed for this scope.

## Prediction origin and temporal audit
Origin: a test post's publication date (model test), or the planning date `as_of` (plan and backtest).

| Input | Ordered by publication date | Value known at origin |
|---|---|---|
| earlier post count, gaps, month, weekday | yes | yes |
| usual views, recent average, momentum, format lift | yes (strictly earlier dates, tested) | **no**: counts recorded at crawl |
| title, tags, duration | - | not guaranteed: may have been edited |
| channel category and video count (sampling) | - | **no**: recorded at crawl |
| subscribers (backtest only) | yes (weekly, before `as_of`) | dated series |

The target is also a crawl-time count, so older posts had longer to collect views, and training labels
did not exist at the simulated date. Results are **retrospective**; they do not show forecasting skill.
A prospective test needs counts captured at prediction time and again after a fixed horizon.
The ablation in `evaluation.json` removes momentum and format lift; usual views still depends on crawl counts.

## Backtest pool
`two_later_posts` uses hindsight (only creators who kept posting). `all_known` does not: missing posts
score zero. Report both. Windows overlap, and neither measures sponsorship return.

Each agent reports status, inputs, findings, evidence, uncertainty, warnings, limitations and duration (`ml/panel.py`).

## Architecture
```mermaid
flowchart LR
  UI[React UI] --> API[FastAPI]
  API --> C[Copilot: rules, optional language model reads intent]
  C --> T[Trend Scout: share forecast]
  C --> I[Influencer Intel: trained model]
  C --> A[Campaign Auditor: rules and statistics]
  T --> O[Budget optimiser: integer programming]
  I --> O
  A --> O
  O --> R[Plan, disagreements, evidence]
```
Very wide ranges count as insufficient evidence (low estimate, one post, capped spend), but only if they proved clearly less accurate on the calibration data.
