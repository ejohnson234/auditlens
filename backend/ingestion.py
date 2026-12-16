import csv
import hashlib
import re
import zipfile
from collections import Counter
from datetime import date, datetime
from decimal import Decimal
from io import BytesIO, StringIO
from time import perf_counter

from openpyxl import load_workbook
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from assurance import Scope
from schema import batches, entries, lines
from simulate import accounts, fields

LIMIT = 32 * 1024**2


class Controls(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    entries: int = Field(ge=0)
    lines: int = Field(ge=0)
    debit: int = Field(ge=0)
    credit: int = Field(ge=0)
    balances: dict[str, int]


def records(data, name):
    if len(data) > LIMIT:
        raise ValueError("32 MiB maximum")
    if name.lower().endswith(".csv") and b"\0" not in data:
        yield from csv.reader(StringIO(data.decode("utf-8-sig")), strict=True)
    elif name.lower().endswith(".xlsx"):
        with zipfile.ZipFile(BytesIO(data)) as archive:
            members = archive.infolist()
            if (
                len(members) > 150
                or sum(m.file_size for m in members) > 64 * 1024**2
                or any(m.filename.lower().endswith(".bin") for m in members)
            ):
                raise ValueError("Unsupported archive")
        book = load_workbook(BytesIO(data), read_only=True, keep_links=False)
        if len(book.sheetnames) != 1:
            raise ValueError("Use one sheet")
        sheet = book.active
        sheet.reset_dimensions()
        for cells in sheet.iter_rows():
            if any(cell.data_type in ("f", "e") for cell in cells):
                raise ValueError("Formula or error cell")
            yield [cell.value for cell in cells]
    else:
        raise ValueError("Expected CSV or XLSX")


def cents(s):
    if not re.fullmatch(r"[0-9]{1,8}(\.[0-9]{1,2})?", s):
        raise ValueError("Invalid amount")
    return int(Decimal(s) * 100)


def validate(data, name, controls=None, mapping=None):
    t = perf_counter()
    source = records(data, name)
    cols = [str(x).strip() for x in next(source, [])]
    header = [(mapping or {}).get(x, x) for x in cols]
    scope = (
        Scope.model_validate(controls)
        if isinstance(controls, dict) and "chart" in controls
        else None
    )
    required = fields + (["entity", "ledger", "currency", "period"] if scope else [])
    if sorted(header) not in [sorted(required), sorted(required + ["reverses"])]:
        raise ValueError("Expected columns: " + ", ".join(required))
    journals = {}
    seen = set()
    issues = []
    count = 0
    for number, raw in enumerate(source, 2):
        count += 1
        if count > 200000:
            raise ValueError("Too many rows")
        try:
            if len(raw) != len(header):
                raise ValueError("Column count")
            r = dict(zip(header, ["" if x is None else str(x).strip() for x in raw]))
            if any(
                (not v and k not in ("approver", "reverses"))
                or len(v) > 160
                or "\0" in v
                for k, v in r.items()
            ):
                raise ValueError("Required field or length")
            d = date.fromisoformat(r["date"].removesuffix(" 00:00:00"))
            p = datetime.fromisoformat(r["posted"])
            if scope:
                for attr in ("entity", "ledger", "currency", "period"):
                    if r.pop(attr) != getattr(scope, attr):
                        raise ValueError("Incorrect " + attr)
                if d.isoformat()[:7] != scope.period:
                    raise ValueError("Incorrect accounting period")
            if p.tzinfo or len(r["posted"]) < 16:
                raise ValueError("Expected local posting time")
            if not scope and (d.year != 2025 or p.year != 2025):
                raise ValueError("Expected FY2025 and local posting time")
            r.update(date=d.isoformat(), posted=p.isoformat())
            if r["kind"] not in ("Manual", "Automated"):
                raise ValueError("Invalid kind")
            a = r.pop("account")
            if a not in (scope.chart if scope else accounts):
                raise ValueError("Unknown account")
            dr, cr = cents(r.pop("debit")), cents(r.pop("credit"))
            if bool(dr) == bool(cr):
                raise ValueError("Use exactly one positive side")
            seq = int(r.pop("sequence"))
            key = r["journal"], seq
            if not 1 <= seq <= 200000 or key in seen:
                raise ValueError("Invalid or duplicate sequence")
            seen.add(key)
            head, items = journals.setdefault(key[0], (r, []))
            if head != r:
                raise ValueError("Conflicting journal header")
            items.append(dict(sequence=seq, account=a, debit=dr, credit=cr, row=number))
        except ValueError as exc:
            issues.append(dict(row=number, error=str(exc)[:200]))
    parsed = perf_counter()
    rejected = len(issues)
    if not count:
        issues.append(dict(row=1, error="Empty file"))
    tb = Counter()
    dr = cr = 0
    for head, items in journals.values():
        debit = sum(line["debit"] for line in items)
        credit = sum(line["credit"] for line in items)
        if debit != credit:
            issues.append(
                dict(
                    row=items[0]["row"],
                    error=f"{head['journal']} difference {debit - credit} cents",
                )
            )
        head["amount"] = debit
        dr += debit
        cr += credit
        for line in items:
            tb[line["account"]] += line["debit"] - line["credit"]
    checked = perf_counter()
    actual = dict(
        entries=len(journals),
        lines=count - rejected,
        debit=dr,
        credit=cr,
        balances=dict(tb),
    )
    schedule = []
    if controls is not None and not scope:
        expected = Controls.model_validate(controls).model_dump()
        if not set(expected["balances"]).issubset(accounts):
            raise ValueError("Unknown control account")
        for k in [
            "entries",
            "lines",
            "debit",
            "credit",
            *sorted(set(tb) | set(expected["balances"])),
        ]:
            if k in ("entries", "lines", "debit", "credit"):
                x, y = expected[k], actual[k]
            else:
                x, y = expected["balances"].get(k, 0), tb[k]
            schedule.append(dict(metric=k, source=x, observed=y, difference=y - x))
    status = (
        "Invalid"
        if issues
        else "Unverified"
        if controls is None
        else "Mismatch"
        if any(s["difference"] for s in schedule)
        else "Reconciled"
    )
    report = dict(
        version="USD-2025.1",
        mapping=mapping or {},
        status=status,
        rows=count,
        rejected=rejected,
        issues=issues[:100],
        issueCount=len(issues),
        actual=actual,
        schedule=schedule,
        times=dict(
            parse=parsed - t,
            balance=checked - parsed,
            reconcile=perf_counter() - checked,
        ),
    )
    if scope:
        report.update(scope.reconcile(journals, actual), version="TB-1.1")
        if issues:
            report["status"] = "Invalid"
    report["times"]["reconcile"] = perf_counter() - checked
    return report, journals


def ingest(conn, eng, name, data, controls=None, mapping=None):
    digest = hashlib.sha256(data).hexdigest()
    if conn.scalar(select(batches.c.id).filter_by(engagement=eng, digest=digest)):
        raise ValueError("Duplicate file in this engagement")
    report, journals = validate(data, name, controls, mapping)
    scope = report.get("scope", {})
    if prior := scope.get("previous"):
        old = conn.scalar(select(batches.c.report).filter_by(engagement=eng, id=prior))
        if (
            not old
            or old["status"] != "Reconciled"
            or any(
                old.get("scope", {}).get(k) != scope[k]
                for k in ("entity", "ledger", "currency")
            )
            or old["scope"]["period"] >= scope["period"]
        ):
            raise ValueError("Invalid prior population")
        current = date.fromisoformat(scope["period"] + "-01")
        from datetime import timedelta

        if (current - timedelta(days=1)).isoformat()[:7] != old["scope"]["period"]:
            raise ValueError("Previous batch must immediately precede this month")
        closing = {r["account"]: r["calculated"] for r in old["trial"]}
        for row in report["trial"]:
            last = closing.pop(row["account"], 0)
            row["previousClosing"] = last
            if (
                row["control"]["opening"] is not None
                and last != row["control"]["opening"]
            ):
                row["issues"].append("Opening differs from previous batch")
                row["status"] = "Mismatch"
                if report["status"] != "Invalid":
                    report["status"] = "Mismatch"
        if any(closing.values()):
            report["errors"].append("Missing accounts with prior balances")
            if report["status"] != "Invalid":
                report["status"] = "Mismatch"
        if set(journals).intersection(
            conn.scalars(select(entries.c.journal).filter_by(batch=prior))
        ):
            raise ValueError("Ambiguous prior journal")
    bid = conn.execute(
        batches.insert().values(
            engagement=eng, filename=name, digest=digest, source=data, report=report
        )
    ).inserted_primary_key[0]
    if report["status"] in ("Reconciled", "Unverified"):
        conn.execute(
            entries.insert(), [dict(**h, batch=bid) for h, _ in journals.values()]
        )
        ids = dict(
            conn.execute(
                select(entries.c.journal, entries.c.id).where(entries.c.batch == bid)
            ).all()
        )
        conn.execute(
            lines.insert(),
            [
                dict(**line, entry=ids[k])
                for k, (_, items) in journals.items()
                for line in items
            ],
        )
    return bid, report
