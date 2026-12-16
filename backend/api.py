import hashlib
import json
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool

from analytics import Policy, catalog, detect
from ingestion import LIMIT, ingest
from schema import batches, db, engagements, entries, lines, reviews, runs, scores
from simulate import accounts

app = FastAPI(title="AuditLens", docs_url="/api/docs", openapi_url="/api/openapi.json")


def connection():
    with db.begin() as conn:
        yield conn


Conn = Depends(connection)


def authorize(token: HTTPAuthorizationCredentials = Depends(HTTPBearer()), c=Conn):
    digest = hashlib.sha256(token.credentials.encode()).hexdigest()
    eng = (
        c.execute(
            select(
                engagements.c.id, engagements.c.name, engagements.c.organization
            ).filter_by(key_hash=digest)
        )
        .mappings()
        .first()
    )
    if not eng:
        raise HTTPException(401, "Invalid access key")
    return dict(eng)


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
    return dict(
        engagement=eng,
        accounts=accounts,
        catalog=catalog,
        policy=Policy().model_dump(),
        batches=many(
            c,
            select(b.id, b.filename, b.digest, b.created, b.report)
            .where(b.engagement == eng["id"])
            .order_by(b.id.desc()),
        ),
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
    b = one(
        c,
        select(batches.c.report).where(
            batches.c.id == bid, batches.c.engagement == eng["id"]
        ),
    )
    if b["report"]["status"] not in ("Reconciled", "Unverified"):
        raise HTTPException(409, "Resolve validation exceptions first")
    return detect(c, bid, policy)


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
    return dict(
        **score,
        lines=many(
            c,
            select(lines)
            .where(lines.c.entry == score["entry"])
            .order_by(lines.c.sequence),
        ),
        history=many(
            c, select(reviews).filter_by(score=sid).order_by(reviews.c.id.desc())
        ),
    )


class Decision(BaseModel):
    status: Literal[
        "Selected", "In review", "Evidence requested", "Completed", "Closed"
    ]
    note: str = Field(min_length=1, max_length=3000, pattern=r"\S")


@app.post("/api/scores/{sid}/reviews")
def review(sid: int, item: Decision, eng=Auth, c=Conn):
    scoped(c, eng, sid)
    c.execute(
        reviews.insert().values(
            score=sid, actor=f"Reviewer {eng['id']}", **item.model_dump()
        )
    )
    return {"saved": True}


@app.get("/api/runs/{rid}/report")
def export(rid: int, eng=Auth, c=Conn):
    run = owned(c, eng, rid)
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
