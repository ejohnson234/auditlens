"""Persist a 1.1 run against the original seeded demo and exercise scoped controls."""

import hashlib
import json
import resource
from pathlib import Path
from time import perf_counter

import numpy as np
from sqlalchemy import select

from analytics import Policy, detect
from api import excel
from experiment import metrics
from ingestion import validate
from schema import batches, db, engagements, entries, runs, scores
from seed import access
from simulation import monthly

if __name__ == "__main__":
    digest = hashlib.sha256(Path("demo/ledger.csv").read_bytes()).hexdigest()
    with db.connect() as c:
        bid, eid, org = c.execute(
            select(batches.c.id, engagements.c.id, engagements.c.organization)
            .join(engagements)
            .where(engagements.c.key_hash == access(), batches.c.digest == digest)
        ).one()
    t = perf_counter()
    with db.begin() as c:
        rid = detect(c, bid, Policy(version="1.1"))
    print("Run", rid, "analysis with commit", perf_counter() - t)
    print("Peak KiB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    with db.begin() as c:
        print(c.scalar(select(runs.c.summary).filter_by(id=rid))["times"])
        labels = json.loads(Path("demo/labels.json").read_text())
        ranked = c.execute(
            select(entries.c.journal, scores.c.priority)
            .join(scores)
            .where(scores.c.run == rid)
            .order_by(entries.c.id.desc())
        ).all()
        print(
            metrics(
                np.array([int(k in labels) for k, _ in ranked]),
                np.array([v for _, v in ranked]),
            )
        )
        t = perf_counter()
        response = excel(
            rid, dict(id=eid, organization=org, role="demo", actor="Benchmark"), c
        )
        print("Workbook", len(response.body), perf_counter() - t)
    for entity in ("East", "West"):
        t = perf_counter()
        data, controls, _ = monthly(25000, 42, "2025-05", entity)
        g = perf_counter()
        report, _ = validate(data, "monthly.csv", controls)
        assert report["status"] == "Reconciled"
        print(entity, report["rows"], g - t, perf_counter() - g, report["times"])
