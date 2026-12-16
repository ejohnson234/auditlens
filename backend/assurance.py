"""One independent source population per batch. All amounts in minor units."""

from collections import Counter
from datetime import date
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, model_validator

Code = Annotated[str, Field(pattern=r"^[A-Za-z0-9_.-]{1,32}$")]
Money = Annotated[int, Field(ge=-(10**15), le=10**15)]
Side = Annotated[int, Field(ge=0, le=10**15)]


class Strict(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class Balance(Strict):
    opening: Money | None = None
    prior: Money | None = None
    debit: Side | None = None
    credit: Side | None = None
    closing: Money | None = None


class Scope(Strict):
    previous: int | None = Field(None, gt=0)
    entity: Code
    ledger: Code
    currency: str = Field(pattern="^(USD|EUR|GBP|CAD)$")
    period: str
    source: Code
    chart: dict[Code, Balance] = Field(min_length=1, max_length=500)
    entries: Side | None = None
    lines: Side | None = None

    @model_validator(mode="after")
    def calendar(self):
        d = date.fromisoformat(self.period + "-01")
        if self.period != d.isoformat()[:7]:
            raise ValueError("Use YYYY-MM")
        return self

    def reconcile(self, journals, actual):
        dr, cr = Counter(), Counter()
        for _, items in journals.values():
            for line in items:
                a = line["account"]
                dr[a] += line["debit"]
                cr[a] += line["credit"]
        rows = []
        errors = []
        missing = False
        for side in ("opening", "prior", "closing"):
            values = [getattr(b, side) for b in self.chart.values()]
            if None not in values and sum(values):
                errors.append(f"Unbalanced {side} trial balance")
        for a, b in sorted(self.chart.items()):
            calc = None if b.opening is None else b.opening + dr[a] - cr[a]
            diff = None if calc is None or b.closing is None else calc - b.closing
            issues = []
            if b.prior is not None and b.opening is not None and b.prior != b.opening:
                issues.append("Opening differs from prior close")
            for side, x in (("debit", dr[a]), ("credit", cr[a])):
                expected = getattr(b, side)
                if expected is not None and x != expected:
                    issues.append(
                        ("Missing " if x < expected else "Unexpected ")
                        + side
                        + " activity"
                    )
            if diff:
                issues.append("Closing difference")
            absent = [k for k, v in b.model_dump().items() if v is None]
            missing |= bool(absent)
            rows.append(
                dict(
                    account=a,
                    control=b.model_dump(),
                    debit=dr[a],
                    credit=cr[a],
                    calculated=calc,
                    difference=diff,
                    issues=issues,
                    missing=absent,
                    status="Mismatch"
                    if issues
                    else "Unverified"
                    if absent
                    else "Reconciled",
                )
            )
        schedule = []
        for k in ("entries", "lines"):
            n = getattr(self, k)
            if n is None:
                missing = True
            else:
                schedule.append(
                    dict(
                        metric=k, source=n, observed=actual[k], difference=actual[k] - n
                    )
                )
        bad = (
            errors
            or any(r["issues"] for r in rows)
            or any(r["difference"] for r in schedule)
        )
        return dict(
            scope=self.model_dump(exclude={"chart"}),
            trial=rows,
            schedule=schedule,
            errors=errors,
            status="Mismatch" if bad else "Unverified" if missing else "Reconciled",
        )


def coverage(populations):
    """Count scoped submissions, without netting unrelated amounts or revisions."""
    groups = {}
    for batch in populations:
        report = batch["report"]
        scope = report.get("scope")
        if not scope:
            continue
        for key in [
            (),
            (scope["entity"],),
            (scope["entity"], scope["ledger"], scope["currency"], scope["period"]),
        ]:
            counts = groups.setdefault(key, Counter())
            counts[report["status"]] += 1
    result = []
    for key, counts in sorted(groups.items()):
        result.append(
            dict(
                scope=list(key),
                counts=dict(counts),
                uploads=sum(counts.values()),
                blocked=counts["Invalid"] + counts["Mismatch"],
                unverified=counts["Unverified"],
            )
        )
    return result
