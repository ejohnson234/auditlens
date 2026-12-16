# API guide

Open /api/docs for OpenAPI. Except for health and documentation, send an Authorization header using Bearer and your local key.

|Route under /api|Operation|
|---|---|
|GET /health|Check migrated engagement table|
|GET /workspace|Load engagement, chart, catalog, default policy, batch reports and historical runs|
|POST /import?filename=ledger.csv|Raw binary body. Optional controls and mapping headers contain compact JSON. Returns batch ID and report.|
|POST /batches/{bid}/runs|Policy JSON. Empty object uses defaults. Returns run ID.|
|GET /runs/{rid}/entries|q searches journal, user and description. account, rule, day, minimum score, amount in cents, queue and zero-based page filter. 25 records plus one lookahead.|
|GET /scores/{sid}|Lines, factors and review history|
|POST /scores/{sid}/reviews|JSON status and nonblank note up to 3,000 characters|
|GET /runs/{rid}/report|Source digest, controls, policy, summary and reviewed items with history|

Use Selected, In review, Evidence requested, Completed or Closed. A valid upload response may describe a blocked batch. Malformed uploads and duplicate bytes usually return 422. Blocked analysis returns 409. Other engagements' objects return 404. Keep metadata small enough for HTTP header limits. The report does not contain a copy of every journal. Retain the source separately.
