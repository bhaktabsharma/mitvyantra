# System design

```mermaid
flowchart LR
  D[Public posts] --> N[Ingest: validate, hash IDs, split by date]
  N --> I[Influencer Intel: trained model]
  N --> T[Trend Scout: five fixed topics]
  N --> A[Campaign Auditor: rules and statistics]
  M[Manager] --> UI[React UI] --> API[FastAPI]
  API --> C[Copilot: text rules, optional language model]
  C --> O[Optimiser: integer programming]
  I --> O
  T --> O
  A --> O
  O --> R[Plan, reasons, disagreements] --> API
  API <--> S[(SQLite: settings, approvals, call count)]
```

- Numbers come from data, the model, the manager or labelled simulations. A language model's intent format has no number fields, and in replies it writes placeholders that code fills in.
- Limits: at most 10 creators by default. A clean creator gets up to 2 posts and 25% of the budget. A flagged or uncertain one gets 1 post and 15%, and all of those together at most 30%.
- Keywords beyond the five topics need at least 3 creators using them, and have no trend forecast of their own.
- Security: input limits, rate limits, security headers, secrets only in environment variables, optional shared password. No user accounts; HTTPS comes from the host.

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
