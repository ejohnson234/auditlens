"""Re-run the demo in an empty DB, then measure authenticated reads."""

import resource
import runpy
import statistics
import time
from pathlib import Path
from fastapi.testclient import TestClient
from sqlalchemy import select
from api import app
from schema import db, engagements, runs

with db.connect() as c:
    if c.scalar(select(engagements.c.id)):
        raise SystemExit("Use an empty migrated benchmark database")
runpy.run_module("seed", run_name="__main__")
with db.connect() as c:
    print(c.scalar(select(runs.c.summary))["times"])
print("Linux peak RSS KiB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
with TestClient(app) as client:
    client.headers["Authorization"] = "Bearer " + Path("demo.key").read_text()
    for path in ["workspace", "runs/1/entries", "scores/1", "runs/1/report"]:
        times = []
        for trial in range(11):
            t = time.perf_counter()
            response = client.get("/api/" + path)
            response.raise_for_status()
            times.append((time.perf_counter() - t) * 1000)
        print(path, round(statistics.median(times[1:]), 2))
