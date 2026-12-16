"""Local provisioning and short-lived opaque sessions."""

import hashlib
import re
import secrets
import time

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import HTTPException
from sqlalchemy import select

from schema import activity, db, engagements, members, sessions

roles = ("admin", "manager", "analyst", "auditor", "reviewer", "reader")
hasher = PasswordHasher()


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def log(c, eng, action, resource):
    c.execute(
        activity.insert().values(
            engagement=eng["id"],
            organization=eng["organization"],
            actor=eng["actor"],
            action=action,
            resource=str(resource),
        )
    )


def provision(c, eid, username, role, password, actor="Local operator"):
    if (
        not re.fullmatch(r"[a-z][a-z0-9._-]{1,39}", username)
        or role not in roles
        or len(password) < 14
    ):
        raise ValueError("Check username, role and password length")
    c.execute(
        members.insert().values(
            engagement=eid,
            username=username,
            password_hash=hasher.hash(password),
            role=role,
        )
    )
    log(
        c,
        dict(
            id=eid,
            organization=c.scalar(select(engagements.c.organization).filter_by(id=eid)),
            actor=actor,
        ),
        "Provision " + role,
        username,
    )


def login(c, eid, username, password):
    m = c.execute(select(members).filter_by(engagement=eid, username=username)).first()
    try:
        if not m or not hasher.verify(m.password_hash, password):
            raise HTTPException(401, "Invalid credentials")
    except VerifyMismatchError:
        raise HTTPException(401, "Invalid credentials")
    token = secrets.token_urlsafe(32)
    c.execute(
        sessions.insert().values(
            member=m.id, digest=digest(token), expires=int(time.time()) + 3600
        )
    )
    log(
        c,
        dict(
            id=eid,
            organization=c.scalar(select(engagements.c.organization).filter_by(id=eid)),
            actor=username,
        ),
        "Login",
        m.id,
    )
    return dict(token=token)


def resolve(c, key):
    cols = [engagements.c.id, engagements.c.name, engagements.c.organization]
    result = (
        c.execute(
            select(*cols, members.c.username.label("actor"), members.c.role)
            .select_from(sessions)
            .join(members)
            .join(engagements)
            .where(sessions.c.digest == digest(key), sessions.c.expires > time.time())
        )
        .mappings()
        .first()
    )
    if result:
        return dict(result)
    demo = c.execute(select(*cols).filter_by(key_hash=digest(key))).mappings().first()
    if demo and not c.scalar(select(members.c.id).filter_by(engagement=demo["id"])):
        return dict(demo, actor="Demo reviewer", role="demo")
    raise HTTPException(401, "Invalid or expired access")


def require(eng, *allowed):
    if eng["role"] not in allowed:
        raise HTTPException(403, "Insufficient permissions")


if __name__ == "__main__":
    import argparse
    from getpass import getpass

    parser = argparse.ArgumentParser()
    parser.add_argument("engagement", type=int)
    parser.add_argument("username")
    parser.add_argument("role", choices=roles)
    args = parser.parse_args()
    with db.begin() as c:
        provision(
            c,
            args.engagement,
            args.username,
            args.role,
            getpass("Password (14+ characters) "),
        )
