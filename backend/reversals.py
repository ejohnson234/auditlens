from collections import Counter
from datetime import date


def assess(rows, history=(), max_days=45, allow_partial=True):
    originals = {r["journal"]: r for r in [*history, *rows] if "journal" in r}
    used = {}
    # Earlier releases in the supplied prior batch consume capacity too.
    for prior in history:
        if ref := prior.get("reverses"):
            cumulative = used.setdefault(ref, Counter())
            for account, debit, credit in prior["legs"]:
                cumulative[account, "debit"] += debit
                cumulative[account, "credit"] += credit
    findings = {}
    for r in sorted(
        (r for r in rows if r.get("reverses")),
        key=lambda r: (r["date"], r["posted"], r["id"]),
    ):
        ref = r["reverses"]
        o = originals.get(ref)
        checks = []
        trace = dict(
            version="1.1",
            original=ref,
            reversal=r["journal"],
            reversed=r["amount"],
            period=r["date"][:7],
            user=r["user"],
            conditions=checks,
        )
        findings[r["id"]] = trace
        if not o:
            checks.append("Original unavailable")
            continue
        days = (date.fromisoformat(r["date"]) - date.fromisoformat(o["date"])).days
        trace.update(
            days=days,
            originalAmount=o["amount"],
            originalPeriod=o["date"][:7],
            originalUser=o["user"],
        )
        if o.get("reverses"):
            checks.append("Reversal chain")
        if days < 0 or days > max_days or r["posted"] < o["posted"]:
            checks.append("Outside reversal window or posted before original")
        if (
            r["user"] != o["user"]
            and r["kind"] == "Manual"
            and r["approver"] in ("", r["user"])
        ):
            checks.append("Changed poster without independent approval")
        if not r["document"] or ref == r["journal"]:
            checks.append("Invalid reference")
        capacity = Counter()
        for a, d, c in o["legs"]:
            capacity[a, "credit"] += d
            capacity[a, "debit"] += c
        cumulative = used.setdefault(ref, Counter())
        if sum(cumulative.values()) >= 2 * o["amount"]:
            checks.append("Duplicate reversal")
        for a, d, c in r["legs"]:
            cumulative[a, "debit"] += d
            cumulative[a, "credit"] += c
        if cumulative - capacity:
            checks.append("Account or side exceeds original")
            trace["excess"] = [
                dict(
                    account=a,
                    side=side,
                    expected=capacity[a, side],
                    observed=cumulative[a, side],
                )
                for a, side in cumulative - capacity
            ]
        if not allow_partial and r["amount"] != o["amount"]:
            checks.append("Partial or unequal reversal")
        trace["cumulative"] = sum(cumulative.values()) // 2
    return findings
