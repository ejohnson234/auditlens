"""Fixed-design Monte Carlo evaluation. No tuning on holdout."""

import argparse
import gzip
import json
from collections import Counter, defaultdict
from datetime import UTC, datetime
from itertools import combinations
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr
from sklearn.metrics import (
    average_precision_score,
    precision_recall_curve,
    roc_auc_score,
)

from analytics import Policy, current, distribution, evaluate
from ingestion import validate
from simulation import monthly

splits = ["history", "development", "calibration", "validation", "holdout"]
budgets = [50, 100, 250, 500, 1000, 2500]
thresholds = [10, 20, 30, 40, 50, 60, 70]


def dataset(n, seed, index, rate):
    data, controls, truth = monthly(
        n, seed, f"2025-{index + 1:02}", rate=rate, inject=index != 0
    )
    report, groups = validate(data, "test.csv", controls)
    if report["status"] != "Reconciled":
        raise ValueError(report)
    rows = []
    for i, (h, legs) in enumerate(groups.values()):
        rows.append(
            dict(
                **h,
                id=i,
                peer=next(leg["account"] for leg in legs if leg["debit"]),
                combo=" ".join(sorted({leg["account"] for leg in legs})),
                legs=[(leg["account"], leg["debit"], leg["credit"]) for leg in legs],
            )
        )
    return rows, truth


def counts(y, selected):
    n = len(selected)
    tp = int(y[selected].sum())
    positives = int(y.sum())
    return dict(
        selected=n,
        recovered=tp,
        fp=n - tp,
        precision=tp / max(1, n),
        recall=tp / max(1, positives),
        f1=2 * tp / max(1, n + positives),
        fpr=(n - tp) / max(1, len(y) - positives),
        hours=n / 4,
    )


def metrics(y, x, ties):
    x = np.array(x)
    order = np.lexsort((ties, -x))
    p, r, _ = precision_recall_curve(y, x)
    result = dict(
        AP=float(average_precision_score(y, x)),
        AUC=float(roc_auc_score(y, x)),
        curve=[[float(a), float(b)] for a, b in zip(r, p)],
        budget={},
    )
    for k in budgets:
        if k > len(y):
            continue
        b = counts(y, order[:k])
        result["budget"][str(k)] = dict(**b, lift=b["precision"] / float(y.mean()))
    return result


def rankings(rows, history, policy):
    old, _ = evaluate(rows, Policy())
    new, _ = evaluate(rows, policy, reference=history)
    peers = defaultdict(list)
    for h in history:
        peers[h["peer"], h["kind"]].append(h["amount"])
    stats = {k: (np.sort(v), distribution(v)) for k, v in peers.items() if len(v) >= 30}
    percentile = []
    robust = []
    for e in rows:
        key = e["peer"], e["kind"]
        q = z = 0
        if key in stats:
            v, s = stats[key]
            a = e["amount"]
            q = float(v.searchsorted(a, side="right") / len(v))
            if s["mad"] > 1e-9:
                z = float(0.67449 * (np.log1p(a / 100) - s["center"]) / s["mad"])
        percentile.append(q)
        robust.append(z)
    scores = dict(
        amount=[e["amount"] for e in rows],
        legacy=[r["priority"] for r in old],
        modern=[r["priority"] for r in new],
        percentile=percentile,
        robust=robust,
    )
    hits = [s["rules"].split() for s in new]
    for code in current:
        scores[code] = [int(code in h) for h in hits]
    return scores, Counter(
        " + ".join(pair) for h in hits for pair in combinations(h, 2)
    )


def evaluate_split(rows, history, truth, seed, policy):
    scores, overlap = rankings(rows, history, policy)
    labels = truth["analytical"]
    tags = [np.atleast_1d(labels.get(e["journal"], [])).tolist() for e in rows]
    y = np.array([int(bool(t)) for t in tags])
    ties = np.random.default_rng(seed).permutation(len(y))
    comparison = {k: metrics(y, x, ties) for k, x in scores.items()}
    sensitivity = {}
    for k in ["legacy", "modern"]:
        x = np.array(scores[k])
        sensitivity[k] = {str(t): counts(y, np.flatnonzero(x >= t)) for t in thresholds}
    scenarios = {}
    for label in sorted(set().union(*tags)):
        ix = [i for i, t in enumerate(tags) if label in t]
        scenarios[label] = dict(
            n=len(ix),
            **{k: sum(scores[k][i] >= 40 for i in ix) / len(ix) for k in sensitivity},
        )
    return dict(
        seed=seed,
        entries=len(y),
        positives=int(y.sum()),
        rankCorrelation=float(spearmanr(scores["legacy"], scores["modern"]).statistic),
        comparison=comparison,
        sensitivity=sensitivity,
        scenarios=scenarios,
        overlap=overlap,
        histogram=Counter(scores["modern"]),
    )


def summary(records):
    values = defaultdict(list)
    for record in records:
        for name, m in record["comparison"].items():
            for key in ["AP", "AUC"]:
                values[name + " " + key].append(m[key])
            for k, b in m["budget"].items():
                for key, v in b.items():
                    values[f"{name} {key}@{k}"].append(v)
        for name, table in record["sensitivity"].items():
            for t, b in table.items():
                for key, v in b.items():
                    values[f"{name} {key}≥{t}"].append(v)
    return {
        k: dict(
            mean=float(np.mean(v)),
            sd=float(np.std(v, ddof=1)) if len(v) > 1 else None,
            **dict(
                zip(
                    ["min", "p10", "median", "p90", "max"],
                    np.percentile(v, [0, 10, 50, 90, 100]).tolist(),
                )
            ),
        )
        for k, v in values.items()
    }


def run(n=3000, seeds=10, start=100, rate=0.025):
    policy = Policy(version="1.1")
    trials = []
    for s in range(start, start + seeds):
        history, _ = dataset(n, s * 10, 0, 0)
        trial = dict(history=s * 10)
        for i, name in enumerate(splits[1:], 1):
            rows, truth = dataset(n, s * 10 + i, i, rate)
            trial[name] = evaluate_split(rows, history, truth, s * 10 + i, policy)
        trials.append(trial)
    return dict(
        id=f"monthly-{start}-{seeds}-{n}-{rate}",
        created=datetime.now(UTC).isoformat(),
        dataset="TB-1.1",
        policy=policy.model_dump(),
        rate=rate,
        periods={k: f"2025-{i + 1:02}" for i, k in enumerate(splits)},
        trials=trials,
        summary=summary([t["holdout"] for t in trials]),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name, default in dict(n=3000, seeds=10, start=100, rate=0.025).items():
        parser.add_argument("--" + name, type=type(default), default=default)
    result = run(**vars(parser.parse_args()))
    Path("evaluation.json.gz").write_bytes(
        gzip.compress(json.dumps(result, allow_nan=False).encode(), mtime=0)
    )
