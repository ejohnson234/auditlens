import hashlib
import json
import os
import secrets
import time
from pathlib import Path

from sqlalchemy import select

from analytics import Policy, detect
from ingestion import ingest
from schema import batches, db, engagements, runs
from simulate import save


def access():
    path = Path("demo.key")
    if not path.exists():
        with os.fdopen(
            os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w"
        ) as f:
            f.write(secrets.token_urlsafe(32))
    return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__ == "__main__":
    key = access()
    start = time.perf_counter()
    save("demo", n=50000, seed=42)
    gen = time.perf_counter()
    data = Path("demo/ledger.csv").read_bytes()
    with db.begin() as c:
        eng = c.scalar(select(engagements.c.id).filter_by(key_hash=key))
        if not eng:
            eng = c.execute(
                engagements.insert().values(
                    key_hash=key,
                    organization="Northstar Supply (fictional)",
                    name="FY 2025 • General ledger",
                )
            ).inserted_primary_key[0]
        bid = c.scalar(
            select(batches.c.id).filter_by(
                engagement=eng, digest=hashlib.sha256(data).hexdigest()
            )
        )
        if not bid:
            bid, report = ingest(
                c,
                eng,
                "ledger.csv",
                data,
                json.loads(Path("demo/controls.json").read_text()),
            )
            print(report)
            assert report["status"] == "Reconciled"
    imported = time.perf_counter()
    with db.begin() as c:
        if not c.scalar(select(runs.c.id).filter_by(batch=bid)):
            detect(c, bid, Policy())
    print(
        dict(
            generate=gen - start,
            import_commit=imported - gen,
            analysis_commit=time.perf_counter() - imported,
        )
    )
