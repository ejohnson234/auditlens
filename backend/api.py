import json
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool

from analytics import Policy, current, detect
from assurance import coverage
from identity import log, login, provision, require, resolve, roles
from ingestion import LIMIT, ingest
from schema import (
    activity,
    batches,
    db,
    engagements,
    entries,
    lines,
    members,
    reviews,
    runs,
    scores,
)
from simulate import accounts
from workbook import build

app = FastAPI(title="AuditLens", docs_url="/api/docs", openapi_url="/api/openapi.json")


def connection():
    with db.begin() as conn:
        yield conn


Conn = Depends(connection)


def authorize(token: HTTPAuthorizationCredentials = Depends(HTTPBearer()), c=Conn):
    return resolve(c, token.credentials)


class Credentials(BaseModel):
    engagement: int
    username: str
    password: str


@app.post("/api/login")
def authenticate(item: Credentials, c=Conn):
    return login(c, item.engagement, item.username, item.password)


Auth = Depends(authorize)


def one(c, query):
    row = c.execute(query).mappings().first()
    if not row:
        raise HTTPException(404, "Record unavailable")
    return dict(row)


def many(c, query):
    return [dict(x) for x in c.execute(query).mappings()]


def owned(c, eng, rid):
    return one(
        c,
        select(runs)
        .join(batches)
        .where(batches.c.engagement == eng["id"], runs.c.id == rid),
    )


@app.get("/api/health")
def health(c=Conn):
    c.execute(select(engagements.c.id).limit(1))
    return {"status": "ok"}


@app.get("/api/workspace")
def workspace(eng=Auth, c=Conn):
    b = batches.c
    populations = many(
        c,
        select(b.id, b.filename, b.digest, b.created, b.report)
        .where(b.engagement == eng["id"])
        .order_by(b.id.desc()),
    )
    return dict(
        engagement=eng,
        roles=roles,
        members=many(
            c,
            select(members.c.username, members.c.role).where(
                members.c.engagement == eng["id"]
            ),
        ),
        accounts=accounts,
        catalog=current,
        policy=Policy(version="1.1").model_dump(),
        batches=populations,
        coverage=coverage(populations),
        runs=many(
            c,
            select(runs)
            .join(batches)
            .where(b.engagement == eng["id"])
            .order_by(runs.c.id.desc()),
        ),
    )


@app.post("/api/import")
async def upload(
    request: Request,
    filename: str = Query(max_length=150),
    controls: str = Header("null"),
    mapping: str = Header("{}"),
    eng=Auth,
    c=Conn,
):
    require(eng, "admin", "manager", "analyst", "demo")
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > LIMIT:
            raise HTTPException(413, "32 MiB maximum")
        data.extend(chunk)
    try:
        args = json.loads(controls), json.loads(mapping)
        if not isinstance(args[1], dict):
            raise ValueError
        bid, report = await run_in_threadpool(
            ingest, c, eng["id"], filename, bytes(data), *args
        )
        for action in ["Import", "Validate", "Reconcile " + report["status"]]:
            log(c, eng, action, bid)
        return dict(id=bid, report=report)
    except IntegrityError:
        raise HTTPException(409, "Conflicting import")
    except Exception as exc:
        raise HTTPException(
            422,
            str(exc)[:220]
            if type(exc) is ValueError
            else "Check file format and control schema",
        ) from exc


@app.post("/api/batches/{bid}/runs")
def analyze(bid: int, policy: Policy, eng=Auth, c=Conn):
    require(eng, "admin", "manager", "analyst", "demo")
    b = one(
        c,
        select(batches.c.report).where(
            batches.c.id == bid, batches.c.engagement == eng["id"]
        ),
    )
    if b["report"]["status"] not in ("Reconciled", "Unverified"):
        raise HTTPException(409, "Resolve validation exceptions first")
    rid = detect(c, bid, policy)
    log(c, eng, "Run policy " + policy.version, rid)
    return rid


@app.get("/api/runs/{rid}/entries")
def explore(
    rid: int,
    q: str = "",
    account: str = "",
    rule: str = "",
    day: str = "",
    minimum: int = Query(0, ge=0, le=100),
    amount: int = Query(0, ge=0),
    queue: bool = False,
    page: int = Query(0, ge=0, le=100000),
    eng=Auth,
    c=Conn,
):
    owned(c, eng, rid)
    s, e, v = scores.c, entries.c, reviews.c
    last = (
        select(v.status)
        .where(v.score == s.id)
        .order_by(v.id.desc())
        .limit(1)
        .scalar_subquery()
    )
    query = (
        select(entries, s.id.label("score"), s.priority, s.rules, last.label("status"))
        .join(scores)
        .where(s.run == rid, s.priority >= minimum, e.amount >= amount)
    )
    if q:
        query = query.where(
            e.journal.ilike(f"%{q}%")
            | e.user.ilike(f"%{q}%")
            | e.description.ilike(f"%{q}%")
        )
    if account:
        query = query.where(
            e.id.in_(select(lines.c.entry).where(lines.c.account == account))
        )
    if day:
        query = query.where(e.date == day)
    if rule:
        query = query.where(s.rules.contains(rule))
    if queue:
        query = query.where(s.id.in_(select(v.score)))
    return many(
        c, query.order_by(s.priority.desc(), s.entry.desc()).offset(25 * page).limit(26)
    )


def scoped(c, eng, sid):
    return one(
        c,
        select(scores)
        .select_from(scores)
        .join(runs, runs.c.id == scores.c.run)
        .join(batches, batches.c.id == runs.c.batch)
        .where(batches.c.engagement == eng["id"], scores.c.id == sid),
    )


@app.get("/api/scores/{sid}")
def detail(sid: int, eng=Auth, c=Conn):
    score = scoped(c, eng, sid)
    history = many(
        c, select(reviews).filter_by(score=sid).order_by(reviews.c.id.desc())
    )
    if eng["role"] == "reader":
        history = [
            dict(id=x["id"], created=x["created"], status=x["status"], actor=x["actor"])
            for x in history
        ]
    return dict(
        **score,
        lines=many(
            c,
            select(lines)
            .where(lines.c.entry == score["entry"])
            .order_by(lines.c.sequence),
        ),
        history=history,
    )


class Decision(BaseModel):
    status: Literal[
        "Selected",
        "In review",
        "Evidence requested",
        "Completed",
        "Closed",
        "Reopened",
        "Returned",
    ]
    investigator: str = ""
    reviewer: str = ""
    evidence: str = Field("", max_length=500)
    conclusion: Literal[
        "",
        "Legitimate",
        "Additional evidence",
        "Accounting exception",
        "Potential misstatement",
        "Authorization exception",
        "Unresolved",
        "Other",
    ] = ""
    note: str = Field(min_length=1, max_length=3000, pattern=r"\S")


@app.post("/api/scores/{sid}/reviews")
def review(sid: int, item: Decision, eng=Auth, c=Conn):
    scoped(c, eng, sid)
    require(eng, "demo", "admin", "manager", "analyst", "auditor", "reviewer")
    c.execute(select(scores.c.id).filter_by(id=sid).with_for_update())
    previous = c.execute(
        select(reviews).filter_by(score=sid).order_by(reviews.c.id.desc())
    ).first()
    details = item.model_dump(exclude={"status", "note"})
    if eng["role"] != "demo":
        prior = previous.details if previous and previous.details else {}
        if item.status in ("Closed", "Reopened", "Returned"):
            require(eng, "admin", "manager", "reviewer")
            if (
                not previous
                or previous.status
                != ("Completed" if item.status != "Reopened" else "Closed")
                or eng["actor"] != prior.get("reviewer")
                or eng["actor"] == previous.actor
                and item.status == "Closed"
            ):
                raise HTTPException(409, "Independent assigned reviewer required")
            details = prior
        else:
            require(eng, "admin", "manager", "analyst", "auditor")
            if previous and previous.status in ("Closed", "Completed"):
                raise HTTPException(409, "Review required")
            team = dict(
                c.execute(
                    select(members.c.username, members.c.role).where(
                        members.c.engagement == eng["id"]
                    )
                ).all()
            )
            if (
                item.investigator == item.reviewer
                or team.get(item.reviewer) not in ("reviewer", "manager", "admin")
                or team.get(item.investigator)
                not in ("admin", "manager", "analyst", "auditor")
            ):
                raise HTTPException(422, "Choose distinct assigned members")
            if eng["role"] not in ("admin", "manager") and (
                item.investigator != eng["actor"]
                or prior.get("investigator", eng["actor"]) != eng["actor"]
                or prior.get("reviewer", item.reviewer) != item.reviewer
            ):
                raise HTTPException(403, "Assignment restricted")
            if item.status == "Completed" and (
                eng["actor"] != item.investigator
                or not item.evidence.strip()
                or not item.conclusion
            ):
                raise HTTPException(
                    422, "Assigned investigator, evidence and conclusion required"
                )
    c.execute(
        reviews.insert().values(
            score=sid,
            actor=eng["actor"],
            status=item.status,
            note=item.note,
            details=details,
        )
    )
    log(c, eng, item.status, sid)
    return {"saved": True}


@app.get("/api/runs/{rid}/report")
def export(rid: int, eng=Auth, c=Conn):
    require(eng, "admin", "manager", "reviewer", "demo")
    run = owned(c, eng, rid)
    log(c, eng, "Report export", rid)
    return dict(
        engagement=eng,
        run=run,
        source=one(
            c,
            select(batches.c.digest, batches.c.filename, batches.c.report).where(
                batches.c.id == run["batch"]
            ),
        ),
        reviews=many(
            c,
            select(reviews, entries.c.journal, scores.c.priority, scores.c.factors)
            .select_from(reviews)
            .join(scores)
            .join(entries)
            .where(scores.c.run == rid)
            .order_by(reviews.c.id),
        ),
        limitations="Investigation priorities only. No fraud determination or audit opinion. Source coverage depends on independent controls.",
    )


@app.get("/api/activity")
def history(eng=Auth, c=Conn):
    require(eng, "admin", "manager", "reviewer", "demo")
    return many(
        c,
        select(activity)
        .filter_by(engagement=eng["id"])
        .order_by(activity.c.id.desc())
        .limit(200),
    )


@app.get("/api/evaluation")
def evaluation(eng=Auth):
    path = Path("evaluation.json.gz")
    if not path.exists():
        raise HTTPException(
            404, "Run python validation.py to generate synthetic results"
        )
    return FileResponse(
        path, media_type="application/json", headers={"Content-Encoding": "gzip"}
    )


@app.get("/api/runs/{rid}/xlsx")
def excel(rid: int, eng=Auth, c=Conn):
    report = export(rid, eng, c)
    selected = c.execute(
        select(
            entries.c.journal,
            entries.c.date,
            entries.c.amount,
            scores.c.priority,
            scores.c.rules,
        )
        .join(scores)
        .where(
            scores.c.run == rid,
            scores.c.priority >= report["run"]["summary"].get("threshold", 40),
        )
        .order_by(scores.c.priority.desc(), scores.c.entry.desc())
    )
    try:
        content = build(report, selected)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    return Response(
        content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=run-{rid}.xlsx"},
    )


class Member(BaseModel):
    username: str
    role: str
    password: str


@app.post("/api/members")
def add_member(item: Member, eng=Auth, c=Conn):
    require(eng, "admin")
    try:
        provision(c, eng["id"], item.username, item.role, item.password, eng["actor"])
    except IntegrityError:
        raise HTTPException(409, "Username in use")
    except ValueError:
        raise HTTPException(422, "Check username, role and password")
    return {"created": item.username}
