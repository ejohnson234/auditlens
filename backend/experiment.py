"""Join labels only after calculating scores. Run after seed.py."""

import hashlib
import json
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score
from sqlalchemy import select

from analytics import Policy, evaluate, population
from schema import batches, db, engagements
from seed import access


def metrics(y, x):
    order = np.argsort(-x, kind="stable")
    result = {
        "AP": round(float(average_precision_score(y, x)), 5),
        "AUC": round(float(roc_auc_score(y, x)), 5),
    }
    for k in (100, 500, 1000):
        result[str(k)] = int(y[order[:k]].sum())
    return result


if __name__ == "__main__":
    digest = hashlib.sha256(Path("demo/ledger.csv").read_bytes()).hexdigest()
    with db.connect() as c:
        bid = c.scalar(
            select(batches.c.id)
            .join(engagements)
            .where(engagements.c.key_hash == access(), batches.c.digest == digest)
        )
        rows = sorted(population(c, bid), key=lambda e: -e["id"])
    scores, summary = evaluate(rows, Policy())
    labels = json.loads(Path("demo/labels.json").read_text())
    y = np.array([int(r["journal"] in labels) for r in rows])
    x = np.array([s["priority"] for s in scores])
    print(Counter(labels.values()))
    print("Amount", metrics(y, np.array([r["amount"] for r in rows])))
    print("Rules", metrics(y, x))
    for t in (10, 20, 30, 40, 50):
        tp = int(y[x >= t].sum())
        count = int((x >= t).sum())
        print(
            t,
            count,
            tp,
            count - tp,
            int(y.sum()) - tp,
            round(tp / count, 4),
            round(tp / y.sum(), 4),
            round(2 * tp / (count + y.sum()), 4),
        )
    print(
        Counter(
            labels[r["journal"]]
            for r, v in zip(rows, x)
            if v >= 40 and r["journal"] in labels
        )
    )
