# Milestone 1 historical measurements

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

## Milestone 1.1 measurements

Linux x86-64, 2 CPU quota, 8 GiB memory limit, Python 3.12.14, PostgreSQL 16.16 Alpine via Docker on loopback and pinned application dependencies. Single fresh loads of seed 42 on this machine used benchmark.py at 75fe85e and on the feature branch. Both processed 50,000 journals and 104,201 lines. Then benchmark_assurance.py persisted a 1.1 run on the feature database, timed the Excel builder via the export function and validated two independent entity extracts. The original seed has no explicit reversals. RSS is process peak through detection and excludes PostgreSQL. Timings are seconds.

|Phase|Original checkout|Feature with 1.0|Feature with 1.1|
|---|---:|---:|---:|
|Generation|1.699|1.611|reused|
|Import and commit|18.039|22.656|reused|
|Parse|3.473|2.897|reused|
|Journal balance|0.119|0.238|reused|
|Legacy controls|0.00017|0.00022|reused|
|Detection and commit|10.412|11.606|9.089|
|Features|0.309|0.184|0.451|
|Statistics|0.135|0.035|0.044|
|Reversal scan|—|—|0.052|
|Rules and scoring|1.350|1.392|1.108|
|Peak RSS KiB|313540|313100|315224|

The earlier 6.07 s measurement was on a different machine configuration. Import increased 4.62 s despite faster parsing. Most of the gap falls outside validation in file handling, persistence and commit. Detection also spends most elapsed time outside in-memory scoring. Experimental runs competed for resources during the feature load. The later 1.1 run reused persisted data and caches. These single timings cannot establish an intrinsic speedup or isolate database execution cost.

|Entity|Lines|Generate|Validate including controls|Trial comparison|
|---|---:|---:|---:|---:|
|East|51999|1.085|1.015|0.0273|
|West|51999|1.394|1.082|0.0241|

Both monthly populations reconciled separately using the same random seed and different entity keys. Validation here excludes persistence. The 1.1 workbook took 0.358 s for 24,724 bytes. Legacy trial schedules are empty by design. The workbook test and browser checks also exercised monthly schedules.

TestClient medians in ms after one warmup and ten measured requests follow. The large initial page latency did not persist on a later check. Fresh-load planner statistics, cache and concurrent load warrant controlled profiling before any capacity claim.

|Endpoint|Original fresh|Feature fresh|Feature later|
|---|---:|---:|---:|
|Workspace|15.30|12.17|14.91|
|First page 1.0|134.09|184.02|12.48|
|Score detail|14.17|15.82|10.41|
|JSON report|10.20|9.42|15.34|
|First page 1.1|—|—|14.07|
|Excel 1.1|—|—|91.63|

To reproduce on an isolated, empty database, migrate to head and run python benchmark.py, then python benchmark_assurance.py from backend. The second command creates a run and an export event. Keep the generated demo key private.
