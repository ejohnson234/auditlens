"""Monthly extract and independent source manifest for TB-1.1."""

import csv
from collections import defaultdict
from decimal import Decimal
from io import StringIO

from simulate import accounts, fields, generate


def monthly(n, seed, period, entity="Northstar", rate=0.025, defect=None, inject=True):
    raw, _, labels = generate(n, seed, rate, period=period)
    source = list(csv.reader(StringIO(raw.decode())))[1:]
    # Ordinary accrual and release, then a second release against the same accrual.
    extra = 3 if inject else 2
    for i in range(extra):
        for j, a in enumerate(["6000", "2200"]):
            day = period + f"-{i + 1:02}"
            source.append(
                [
                    f"JE-{n + i + 1:06}",
                    day,
                    day + "T10:00",
                    "ERP",
                    "r.davis",
                    "Automated",
                    "Accrual",
                    f"GL{seed}-{i}",
                    j + 1,
                    a,
                    250 if j == bool(i) else 0,
                    0 if j == bool(i) else 250,
                ]
            )
    if inject:
        labels[f"JE-{n + 3:06}"] = "repeat reversal"
    chart = {
        a: dict(opening=v, prior=v, closing=v, debit=0, credit=0)
        for a in accounts
        for v in [dict(zip(["1000", "2500"], [1000000, -1000000])).get(a, 0)]
    }
    controls = dict(
        entity=entity,
        ledger="GL",
        currency="USD",
        period=period,
        chart=chart,
        source=f"TB-{seed}",
        entries=n + extra,
        lines=len(source),
    )
    truth = defaultdict(dict)
    truth["analytical"] = labels
    truth["defects"] = {}
    truth["authorization"] = {}
    truth["unusual"] = {}
    out = StringIO()
    w = csv.writer(out)
    w.writerow(fields + ["entity", "ledger", "currency", "period", "reverses"])
    for i, row in enumerate(source):
        a = chart[row[9]]
        d, c = (int(Decimal(x) * 100) for x in row[10:])
        a["debit"] += d
        a["credit"] += c
        a["closing"] += d - c
        if row[3] == row[4]:
            truth["authorization"][row[0]] = "self"
        if row[0] not in labels and d >= 5000000:
            truth["unusual"][row[0]] = "large legitimate"
        if defect and row[0] == "JE-000001":
            truth["defects"][row[0]] = defect
            if defect == "missing" or (defect == "line" and i == 0):
                continue
            if defect == "duplicate":
                w.writerow(row + [entity, "GL", "USD", period, ""])
        w.writerow(
            row
            + [
                entity,
                "GL",
                "USD",
                period,
                f"JE-{n + 1:06}" if i >= len(source) - 2 * (extra - 1) else "",
            ]
        )
    return out.getvalue().encode(), controls, dict(truth)


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path

    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=11)
    parser.add_argument("--period", default="2025-05")
    parser.add_argument("--entity", default="Northstar")
    parser.add_argument("--n", type=int, default=500)
    parser.add_argument("--rate", type=float, default=0.025)
    parser.add_argument("--defect", choices=["line", "missing", "duplicate"])
    data, controls, truth = monthly(**vars(parser.parse_args()))
    folder = Path("demo/monthly")
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "ledger.csv").write_bytes(data)
    for name, values in dict(controls=controls, **truth).items():
        (folder / (name + ".json")).write_text(json.dumps(values))
