"""Entry-level analytics. No label or scenario inputs."""

import calendar
from collections import Counter, defaultdict
from datetime import date, datetime
from time import perf_counter

import numpy as np
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select

from reversals import assess
from schema import batches, entries, lines, runs, scores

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


current = {**catalog, "R012": ("Linked reversal exception", 35)}
categories = {
    "timing": ["R001", "R002"],
    "magnitude": ["R003", "R004"],
    "repeat": ["R005", "R006"],
    "context": ["R007", "R008", "R009", "R010"],
    "authorization": ["R011"],
    "reversal": ["R012"],
}


class Policy(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    version: str = Field(default="1.0", pattern=r"^1\.[01]$")
    weights: dict[str, int] = Field(
        default_factory=lambda: {k: v for k, (_, v) in catalog.items()}
    )
    caps: dict[str, int] = {
        "timing": 12,
        "magnitude": 55,
        "repeat": 35,
        "context": 30,
        "authorization": 40,
        "reversal": 40,
    }
    threshold: int = Field(40, ge=1, le=100)
    mandatory: list[str] = []
    max_days: int = Field(45, ge=1, le=365)
    allow_partial: bool = True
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
        codes = current if self.version == "1.1" else catalog
        if self.version == "1.1" and "weights" not in self.model_fields_set:
            self.weights = {k: v for k, (_, v) in current.items()}
            self.weights["R003"] = 50
        if (
            self.caps.keys() != categories.keys()
            or any(not 0 <= v <= 100 for v in self.caps.values())
            or not set(self.mandatory) <= codes.keys()
            or self.start >= self.end
            or self.weights.keys() != codes.keys()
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


def evaluate(rows, policy, reference=None, history=()):
    start = perf_counter()
    modern = policy.version == "1.1"
    base = rows if reference is None else reference
    if not base:
        raise ValueError("Empty reference")

    def peer_key(e):
        return e["peer"] + " / " + e["kind"] if modern else e["peer"]

    peers = defaultdict(list)
    docs = defaultdict(list)
    combos, users, months = Counter(), Counter(), Counter()
    for e in base:
        peer = peer_key(e)
        peers[peer].append(e["amount"])
        users[peer, e["user"]] += 1
        combos[e["combo"]] += 1
    for e in rows:
        doc = e["document"]
        if modern:
            doc = "".join(c for c in doc.upper() if c.isalnum()) or doc
        docs[doc, e["combo"]].append((e["amount"], e["id"]))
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
    before = perf_counter()
    links = (
        assess(rows, history, policy.max_days, policy.allow_partial) if modern else {}
    )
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
        peer = peer_key(e)
        p = stats.get(peer, {"n": 0})
        z = 0
        if dt.weekday() >= 5:
            hit("R001", dt.strftime("%A %d %b"))
        if not policy.start <= dt.hour < policy.end:
            hit("R002", f"{dt:%H:%M} outside {policy.start:02}:00–{policy.end:02}:00")
        if p["n"] >= 30 and p["mad"] > 1e-9:
            z = 0.67449 * (np.log1p(a / 100) - p["center"]) / p["mad"]
            if z > policy.z:
                hit("R003", f"Log MAD z {z:.2f} > {policy.z} · {peer}, n={p['n']}")
        if a % (100 * policy.round_usd) == 0:
            hit("R004", f"Multiple of {policy.round_usd:,} currency units")
        if e["id"] in exact:
            hit("R005", "Same document, account set and amount")
        elif e["id"] in near:
            hit("R006", f"Same document and accounts within {policy.near_cents}¢")
        freq = combos[e["combo"]]
        if freq / len(base) < policy.rare:
            hit("R007", f"{e['combo']} · {freq}/{len(base)} below {policy.rare:.2%}")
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
        link = links.get(e["id"])
        if link and link["conditions"]:
            hit("R012", str(link))
        if modern:
            remaining = policy.caps.copy()
            for f in factors:
                code = f["code"]
                category = next(k for k, v in categories.items() if code in v)
                if code == "R003":
                    f["points"] = round(f["points"] * min(1, z / (policy.z * 1.6)))
                f["points"] = min(f["points"], remaining[category])
                remaining[category] -= f["points"]
            if any(f["code"] in policy.mandatory for f in factors):
                factors[0]["reason"] += " · mandatory review floor applied"
        priority = min(100, sum(f["points"] for f in factors))
        if modern and any(f["code"] in policy.mandatory for f in factors):
            priority = max(priority, policy.threshold)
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
        links=list(links.values()),
        threshold=policy.threshold,
        overall=overall,
        months=dict(sorted(months.items())),
        counts=dict(counts),
        bands=[bands[i] for i in range(5)],
        flagged=sum(bool(s["rules"]) for s in result),
        high=sum(s["priority"] >= policy.threshold for s in result),
        times=dict(
            features=features - start,
            stats=before - features,
            reversals=calculated - before,
            rules_scoring=perf_counter() - calculated,
        ),
    )


def population(conn, bid):
    rows = {
        e.id: dict(e._mapping, accounts=set(), legs=[])
        for e in conn.execute(select(entries).filter_by(batch=bid))
    }
    for line in conn.execute(
        select(lines)
        .join(entries)
        .where(entries.c.batch == bid)
        .order_by(lines.c.sequence)
    ):
        e = rows[line.entry]
        e["legs"].append((line.account, line.debit, line.credit))
        e["accounts"].add(line.account)
        if line.debit:
            e.setdefault("peer", line.account)
    for e in rows.values():
        e["combo"] = " ".join(sorted(e.pop("accounts")))
    return list(rows.values())


def detect(conn, bid, policy):
    rows = population(conn, bid)
    history = []
    batch = conn.execute(
        select(batches.c.engagement, batches.c.report).filter_by(id=bid)
    ).one()
    scope = batch.report.get("scope", {})
    prior = scope.get("previous")
    if prior and policy.version == "1.1":
        history = population(conn, prior)
        if {r["journal"] for r in history} & {r["journal"] for r in rows}:
            raise ValueError("Ambiguous prior journal")
    result, summary = evaluate(rows, policy, history=history)
    rid = conn.execute(
        runs.insert().values(batch=bid, config=policy.model_dump(), summary=summary)
    ).inserted_primary_key[0]
    conn.execute(scores.insert(), [dict(**item, run=rid) for item in result])
    return rid
