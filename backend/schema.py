import os

from sqlalchemy import (
    JSON,
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    LargeBinary,
    MetaData,
    Table,
    UniqueConstraint,
    create_engine,
    event,
    func,
)
from sqlalchemy import Column as C
from sqlalchemy import Integer as I
from sqlalchemy import String as S

db = create_engine(os.getenv("DATABASE_URL", "sqlite:///audit.db"))
if db.dialect.name == "sqlite":

    @event.listens_for(db, "connect")
    def foreign_keys(conn, _):
        conn.execute("PRAGMA foreign_keys=ON")


meta = MetaData()


def pk():
    return C("id", I, primary_key=True)


def ref(name):
    return C(
        name,
        I,
        ForeignKey(
            {"batch": "batches", "entry": "entries"}.get(name, name + "s") + ".id"
        ),
        nullable=False,
        index=True,
    )


def stamp():
    return C("created", DateTime, server_default=func.now(), nullable=False)


def string(name):
    return C(name, S, nullable=False)


engagements = Table(
    "engagements",
    meta,
    pk(),
    string("organization"),
    string("name"),
    string("key_hash"),
    UniqueConstraint("key_hash"),
)
batches = Table(
    "batches",
    meta,
    pk(),
    ref("engagement"),
    stamp(),
    string("filename"),
    string("digest"),
    C("source", LargeBinary, nullable=False),
    C("report", JSON, nullable=False),
    UniqueConstraint("engagement", "digest"),
)
entries = Table(
    "entries",
    meta,
    pk(),
    ref("batch"),
    string("journal"),
    C("reverses", S),
    string("date"),
    string("posted"),
    string("user"),
    string("approver"),
    string("kind"),
    string("description"),
    string("document"),
    C("amount", BigInteger, nullable=False),
    UniqueConstraint("batch", "journal"),
)
lines = Table(
    "lines",
    meta,
    pk(),
    ref("entry"),
    C("sequence", I, nullable=False),
    string("account"),
    C("debit", BigInteger, nullable=False),
    C("credit", BigInteger, nullable=False),
    C("row", I, nullable=False),
    CheckConstraint("(debit>0 AND credit=0) OR (credit>0 AND debit=0)"),
    UniqueConstraint("entry", "sequence"),
)
runs = Table(
    "runs",
    meta,
    pk(),
    ref("batch"),
    stamp(),
    C("config", JSON, nullable=False),
    C("summary", JSON, nullable=False),
)
scores = Table(
    "scores",
    meta,
    pk(),
    ref("run"),
    ref("entry"),
    C("priority", I, nullable=False),
    string("rules"),
    C("factors", JSON, nullable=False),
    UniqueConstraint("run", "entry"),
    Index("ranking", "run", "priority", "entry"),
)
reviews = Table(
    "reviews",
    meta,
    pk(),
    ref("score"),
    stamp(),
    string("status"),
    string("note"),
    C("details", JSON),
    string("actor"),
)

members = Table(
    "members",
    meta,
    pk(),
    ref("engagement"),
    string("username"),
    string("password_hash"),
    string("role"),
    UniqueConstraint("engagement", "username"),
)
sessions = Table(
    "sessions",
    meta,
    pk(),
    ref("member"),
    string("digest"),
    C("expires", BigInteger, nullable=False),
    UniqueConstraint("digest"),
)
activity = Table(
    "activity",
    meta,
    pk(),
    ref("engagement"),
    stamp(),
    string("organization"),
    string("actor"),
    string("action"),
    string("resource"),
)
