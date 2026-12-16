# Measurements

Cloud Linux x86-64, 4 CPU quota, 32 GiB memory limit. Python 3.12.14 and pinned backend packages, PostgreSQL 16 Alpine in local Docker, 50,000 entries, 104,201 lines. Two fresh PostgreSQL loads of seed 42 measured with perf_counter in seconds.

|Phase|Initial|Instrumented|
|---|---:|---:|
|Generate and write files|0.704|1.001|
|Import with DB commit|7.552|10.812|
|Parse and schema checks within import|1.059|1.899|
|Balance within import|0.069|0.103|
|Control comparison within import|0.00014|0.00046|
|Detection with DB reads and commit|4.537|6.070|
|Feature aggregation within detection|0.315|0.242|
|Peer and population statistics|0.074|0.114|
|Rule execution and scoring|0.407|1.008|

The instrumented run used benchmark.py on a separate empty migrated database. Peak Python RSS through seeding was 313,396 KiB via Linux getrusage(RUSAGE_SELF). This excludes the database and browser. Import overhead beyond validation includes raw file reads, hashing, inserts, ID retrieval and commit. It is not an isolated insert time. Detection includes loading and joining persisted records. Substeps overlap parent intervals.

Authenticated TestClient medians over ten calls after one warmup were 7.61 ms for workspace, 8.20 ms for first ranked page, 7.78 ms for score detail and 8.49 ms for report. These exclude network and rendering. Shared machine load varied. No concurrent-load or production latency claim follows.

To repeat, set DATABASE_URL to an empty dedicated database, run alembic upgrade head and python benchmark.py from backend. The benchmark populates that database and regenerates local demo files. Existing engagements block the benchmark.
