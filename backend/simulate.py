"""Generate the source ledger and independent pre-extraction totals."""

import calendar
import csv
import json
import random
from collections import Counter
from datetime import datetime
from decimal import Decimal
from io import StringIO
from pathlib import Path

accounts = dict(
    zip(
        [
            "1000",
            "1100",
            "1200",
            "1300",
            "1500",
            "1590",
            "2000",
            "2100",
            "2200",
            "2500",
            "4000",
            "4100",
            "6000",
            "6100",
            "6200",
            "6300",
            "6400",
        ],
        [
            "Cash",
            "Receivables",
            "Inventory",
            "Prepaid",
            "Equipment",
            "Accumulated depreciation",
            "Payables",
            "Payroll payable",
            "Accruals",
            "Debt",
            "Sales",
            "Returns",
            "Operations",
            "Payroll",
            "Depreciation",
            "Interest",
            "Travel",
        ],
    )
)
events = [
    ("Credit sale", 1100, 4000, 24),
    ("Retail sale", 1000, 4000, 15),
    ("Collection", 1000, 1100, 17),
    ("Stock receipt", 1200, 2000, 9),
    ("Vendor invoice", 6000, 2000, 9),
    ("Payment", 2000, 1000, 10),
    ("Travel", 6400, 1000, 4),
    ("Payroll accrual", 6100, 2100, 2),
    ("Payroll settlement", 2100, 1000, 2),
    ("Insurance", 1300, 1000, 1),
    ("Equipment", 1500, 2000, 1),
    ("Depreciation", 6200, 1590, 2),
    ("Accrual", 6000, 2200, 3),
    ("Borrowing", 1000, 2500, 1),
    ("Interest", 6300, 1000, 1),
    ("Sales allowance", 4100, 1100, 2),
    ("Reclassification", 6400, 6000, 1),
    ("Accrual reversal", 2200, 6000, 2),
]
fields = [
    "journal",
    "date",
    "posted",
    "user",
    "approver",
    "kind",
    "description",
    "document",
    "sequence",
    "account",
    "debit",
    "credit",
]
scenarios = ["duplicate", "near", "large", "weekend", "late", "rare", "close", "self"]


def generate(n=50000, seed=42, rate=0.025, defect=None, period=None):
    rng = random.Random(seed)
    out = StringIO(newline="")
    writer = csv.writer(out)
    writer.writerow(fields)
    labels = {}
    tb = Counter()
    count = total = 0
    previous = None
    for i in range(n):
        scenario = rng.choice(scenarios) if i and rng.random() < rate else None
        if scenario in ("duplicate", "near"):
            header, parts = previous
            if scenario == "near":
                parts = [
                    (a, v + (1 if j == 0 else -1 if j == len(parts) - 1 else 0))
                    for j, (a, v) in enumerate(parts)
                ]
        else:
            desc, d, c, _ = rng.choices(events, weights=[e[-1] for e in events])[0]
            month = rng.choices(range(1, 13), weights=[7] * 9 + [9, 12, 15])[0]
            year = 2025
            if period:
                year, month = map(int, period.split("-"))
            end = calendar.monthrange(year, month)[1]
            day = rng.randint(1, end)
            manual = (
                desc in ("Accrual", "Sales allowance", "Reclassification")
                or rng.random() < 0.12
                or scenario in ("large", "close", "self", "rare")
            )
            if desc.startswith("Payroll"):
                day = rng.choice([15, end])
            if desc == "Depreciation" or scenario == "close":
                day = end
            hour = (
                23
                if scenario == "late"
                else rng.randint(8, 17)
                if manual or rng.random() < 0.89
                else 2
            )
            dt = datetime(year, month, day, hour, rng.randrange(60))
            if scenario == "weekend":
                dt = dt.replace(
                    day=next(k for k in range(1, 8) if dt.replace(day=k).weekday() == 5)
                )
            elif (
                dt.weekday() > 4
                and rng.random() < 0.9
                and day < end - 1
                and not desc.startswith("Payroll")
            ):
                dt = dt.replace(day=day + 2)
            user = (
                rng.choice(["m.chen", "a.patel"] if d < 4000 else ["s.bell", "a.patel"])
                if manual
                else "ERP"
            )
            header = [
                dt.date().isoformat(),
                dt.isoformat(),
                user,
                user if scenario == "self" else "r.davis",
                "Manual" if manual else "Automated",
                desc,
                f"TX{rng.randrange(10**8):08}",
            ]
            amt = max(
                100,
                int(rng.lognormvariate(11 if desc == "Retail sale" else 12.5, 1.25)),
            )
            if desc.startswith("Payroll"):
                amt = 7200000
            if rng.random() < 0.06:
                amt = (amt // 100000 + 1) * 100000
            if scenario == "large":
                amt *= 80
            if scenario == "rare":
                d, c = rng.choice([1500, 1300, 1200]), rng.choice([4000, 2100, 1590])
            parts = [(d, amt), (c, -amt)]
            if desc == "Vendor invoice" and not scenario:
                parts = [(d, amt - amt // 5), (6400, amt // 5), (c, -amt)]
        previous = header, parts
        journal = f"JE-{i + 1:06}"
        if scenario:
            labels[journal] = scenario
        for j, (account, v) in enumerate(parts, 1):
            count += 1
            total += max(v, 0)
            tb[str(account)] += v
            row = [
                journal,
                *header,
                j,
                account,
                Decimal(max(v, 0)) / 100,
                Decimal(max(-v, 0)) / 100,
            ]
            if i == 0 and defect:
                if defect == "missing" or (defect == "line" and j == 1):
                    continue
                if j == 1:
                    row[
                        {
                            "account": 9,
                            "date": 1,
                            "amount": 10,
                            "blank": 3,
                            "duplicate": 8,
                            "imbalance": 10,
                        }[defect]
                    ] = {
                        "account": "9999",
                        "date": "bad",
                        "amount": "1.001",
                        "blank": "",
                        "duplicate": 2,
                        "imbalance": "0.01",
                    }[defect]
            writer.writerow(row)
    return (
        out.getvalue().encode(),
        dict(entries=n, lines=count, debit=total, credit=total, balances=dict(tb)),
        labels,
    )


def save(folder, **opts):
    path = Path(folder)
    path.mkdir(exist_ok=True)
    data, controls, labels = generate(**opts)
    (path / "ledger.csv").write_bytes(data)
    for name, value in [
        ("controls", controls),
        ("labels", labels),
        (
            "defects",
            dict(options=opts, affected="JE-000001" if opts.get("defect") else None),
        ),
    ]:
        (path / (name + ".json")).write_text(json.dumps(value))


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--n", type=int, default=50000)
    p.add_argument("--rate", type=float, default=0.025)
    p.add_argument(
        "--defect",
        choices=[
            "missing",
            "line",
            "account",
            "date",
            "amount",
            "blank",
            "duplicate",
            "imbalance",
        ],
    )
    save("demo", **vars(p.parse_args()))
