"""Entry-level analytics. No label or scenario inputs."""

import calendar
from collections import Counter, defaultdict
from datetime import date, datetime
from time import perf_counter

import numpy as np
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select

from schema import entries, lines, runs, scores

catalog = {
    "R001": ("Weekend posting", 8),
    "R002": ("Outside business hours", 10),
    "R003": ("Large for debit account", 30),
    "R004": ("Round amount", 8),
    "R005": ("Exact duplicate pattern", 35),
    "R006": ("Near duplicate", 24),
    "R007": ("Rare account combination", 15),
    "R008": ("Manual close adjustment", 22),
    "R009": ("Unusual user mix", 14),
    "R010": ("Sensitive manual posting", 18),
    "R011": ("Approval exception", 32),
}


class Policy(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    version: str = Field(default="1.0", pattern=r"^1\.0$")
    weights: dict[str, int] = Field(
        default_factory=lambda: {k: v for k, (_, v) in catalog.items()}
    )
    z: float = Field(3.5, gt=0, le=20)
    start: int = Field(8, ge=0, le=23)
    end: int = Field(18, ge=1, le=24)
    round_usd: int = Field(1000, ge=1)
    rare: float = Field(0.002, ge=0, le=1)
    close_days: int = Field(3, ge=1, le=31)
    near_cents: int = Field(100, ge=1)
    user_share: float = Field(0.01, ge=0, le=1)
    sensitive: list[str] = ["1000", "4000", "2500"]

    @model_validator(mode="after")
    def check(self):
        if (
            self.start >= self.end
            or self.weights.keys() != catalog.keys()
            or any(not 0 <= w <= 100 for w in self.weights.values())
        ):
            raise ValueError("Invalid policy")
        return self


def distribution(values):
    x = np.log1p(np.array(values) / 100)
    center = np.median(x)
    mad = float(np.median(abs(x - center)))
    q1, median, q3, p95 = map(float, np.percentile(values, [25, 50, 75, 95]))
    return dict(
        n=len(values),
        median=median,
        iqr=q3 - q1,
        p95=p95,
        center=float(center),
        mad=mad,
    )


def evaluate(rows, policy):
    start = perf_counter()
    peers = defaultdict(list)
    docs = defaultdict(list)
    combos, users, months = Counter(), Counter(), Counter()
    for e in rows:
        peer = e["peer"]
        peers[peer].append(e["amount"])
        users[peer, e["user"]] += 1
        combos[e["combo"]] += 1
        docs[e["document"], e["combo"]].append((e["amount"], e["id"]))
        months[e["date"][:7]] += 1
    near = set()
    exact = set()
    for group in docs.values():
        group.sort()
        for (a, i), (b, j) in zip(group, group[1:]):
            if a == b:
                exact.update((i, j))
            elif b - a <= policy.near_cents:
                near.update((i, j))
    features = perf_counter()
    stats = {k: distribution(v) for k, v in peers.items()}
    overall = distribution([r["amount"] for r in rows])
    calculated = perf_counter()
    result = []
    counts = Counter()
    bands = Counter()
    for e in rows:
        factors = []

        def hit(code, reason):
            counts[code] += 1
            factors.append(dict(code=code, reason=reason, points=policy.weights[code]))

        dt = datetime.fromisoformat(e["posted"])
        d = date.fromisoformat(e["date"])
        distance = calendar.monthrange(d.year, d.month)[1] - d.day
        m = e["kind"] == "Manual"
        a = e["amount"]
        peer = e["peer"]
        p = stats[peer]
        if dt.weekday() >= 5:
            hit("R001", dt.strftime("%A %d %b"))
        if not policy.start <= dt.hour < policy.end:
            hit("R002", f"{dt:%H:%M} outside {policy.start:02}:00–{policy.end:02}:00")
        if p["n"] >= 30 and p["mad"] > 1e-9:
            z = 0.67449 * (np.log1p(a / 100) - p["center"]) / p["mad"]
            if z > policy.z:
                hit("R003", f"Log MAD z {z:.2f} > {policy.z} · {peer}, n={p['n']}")
        if a % (100 * policy.round_usd) == 0:
            hit("R004", f"Multiple of ${policy.round_usd:,}")
        if e["id"] in exact:
            hit("R005", "Same document, account set and amount")
        elif e["id"] in near:
            hit("R006", f"Same document and accounts within {policy.near_cents}¢")
        freq = combos[e["combo"]]
        if freq / len(rows) < policy.rare:
            hit("R007", f"{e['combo']} · {freq}/{len(rows)} below {policy.rare:.2%}")
        if m and distance < policy.close_days:
            hit("R008", f"{distance} days to month end < {policy.close_days}")
        n = users[peer, e["user"]]
        if p["n"] >= 30 and n / p["n"] < policy.user_share:
            hit(
                "R009",
                f"{e['user']} · {n}/{p['n']} for {peer} below {policy.user_share:.2%}",
            )
        touched = sorted(set(e["combo"].split()) & set(policy.sensitive))
        if m and touched:
            hit("R010", "Manual · " + ", ".join(touched))
        if m and (not e["approver"] or e["user"] == e["approver"]):
            hit("R011", "Self-approved" if e["approver"] else "Missing approver")
        priority = min(100, sum(f["points"] for f in factors))
        bands[priority // 20 if priority < 100 else 4] += 1
        result.append(
            dict(
                entry=e["id"],
                priority=priority,
                rules=" ".join(f["code"] for f in factors),
                factors=factors,
            )
        )
    return result, dict(
        accounts=stats,
        overall=overall,
        months=dict(sorted(months.items())),
        counts=dict(counts),
        bands=[bands[i] for i in range(5)],
        flagged=sum(bool(s["rules"]) for s in result),
        high=sum(s["priority"] >= 40 for s in result),
        times=dict(
            features=features - start,
            stats=calculated - features,
            rules_scoring=perf_counter() - calculated,
        ),
    )


def population(conn, bid):
    rows = {
        e.id: dict(e._mapping, accounts=set())
        for e in conn.execute(select(entries).filter_by(batch=bid))
    }
    for line in conn.execute(
        select(lines)
        .join(entries)
        .where(entries.c.batch == bid)
        .order_by(lines.c.sequence)
    ):
        e = rows[line.entry]
        e["accounts"].add(line.account)
        if line.debit:
            e.setdefault("peer", line.account)
    for e in rows.values():
        e["combo"] = " ".join(sorted(e.pop("accounts")))
    return list(rows.values())


def detect(conn, bid, policy):
    rows = population(conn, bid)
    result, summary = evaluate(rows, policy)
    rid = conn.execute(
        runs.insert().values(batch=bid, config=policy.model_dump(), summary=summary)
    ).inserted_primary_key[0]
    conn.execute(scores.insert(), [dict(**item, run=rid) for item in result])
    return rid
