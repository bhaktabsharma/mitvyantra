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
