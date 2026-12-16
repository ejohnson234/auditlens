# Architecture

A modular monolith keeps source retention, journal insertion and quarantine in one transaction. A separate transaction records each detection run and its scores. Splitting ingestion into services would require coordinating partial failures across stores. The tradeoff is synchronous requests, memory proportional to population size and a database connection occupied during analysis.

```mermaid
flowchart LR
  Source[Simulation or upload] --> Parse[Schema and line checks]
  Parse --> Balance[Group by journal]
  Balance --> Controls[Compare independent totals]
  Controls -->|Invalid or mismatch| Quarantine[Batch report only plus raw source]
  Controls -->|Verified or explicitly unverified| Ledger[(Journal tables)]
  Ledger --> Rules[Features and versioned policy]
  Rules --> Scores[(Run results)]
  Scores --> UI[FastAPI and React]
  UI --> History[(Review events)]
  Labels[Separate synthetic labels] --> Evaluation[Offline experiment]
  Rules --> Evaluation
  Evaluation --> Archive[Compressed synthetic results]
  Archive --> UI
  UI --> Excel[Authorized workbook]
```

```mermaid
erDiagram
  ENGAGEMENTS ||--o{ MEMBERS : assigns
  MEMBERS ||--o{ SESSIONS : authenticates
  ENGAGEMENTS ||--o{ ACTIVITY : records
  ENGAGEMENTS ||--o{ BATCHES : owns
  BATCHES ||--o{ ENTRIES : contains
  ENTRIES ||--|{ LINES : groups
  BATCHES ||--o{ RUNS : analyzed
  RUNS ||--|{ SCORES : produces
  ENTRIES ||--o{ SCORES : receives
  SCORES ||--o{ REVIEWS : records
```

schema.py defines relational constraints. ingestion.py and analytics.py own batch processing. api.py enforces access and paginates results. Scalar keys and ranking indexes support drilldown. JSON snapshots avoid rewriting historical configurations when weights change. Historical rule names currently depend on the version 1 catalog. PostgreSQL is the benchmark store. SQLite offers a single-file development alternative with lower write concurrency and different locking and type enforcement.

Migration 110_links adds nullable entries.reverses. Dangling source IDs remain observable. Migration 111_access adds review details, members, sessions and activity. No existing score or review is rewritten. Batch report JSON carries the chart, source reference, scope and trial rows. This keeps historical upload snapshots self-contained while limiting indexed cross-period queries. Batch-local uniqueness prevents collisions across entities. Coverage counts uploads by engagement, entity and month without aggregating financial amounts. Reports and reviews join back to the authorized engagement. The experiment archive is shared synthetic research data and contains no operational records.
