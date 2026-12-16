import hashlib
import os
import uuid
from sqlalchemy.schema import CreateSchema, DropSchema
import json
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook
from sqlalchemy import create_engine, func, select
from sqlalchemy.pool import StaticPool

import api
from analytics import Policy, catalog, evaluate
from ingestion import cents, validate
from schema import engagements, entries, meta
from simulate import fields, generate


@pytest.mark.parametrize(
    "defect", ["line", "account", "date", "amount", "blank", "duplicate", "imbalance"]
)
def test_invalid(defect):
    data, controls, _ = generate(12, defect=defect)
    r, _ = validate(data, "test.csv", controls)
    assert r["status"] == "Invalid" and r["issues"]
    assert r["rows"] == r["rejected"] + r["actual"]["lines"]


def test_missing_balanced():
    data, controls, _ = generate(100, defect="missing")
    r, _ = validate(data, "test.csv", controls)
    assert r["status"] == "Mismatch" and r["actual"]["debit"] == r["actual"]["credit"]
    assert r["schedule"][0]["difference"] == -1
    assert validate(data, "test.csv")[0]["status"] == "Unverified"


def test_account_control():
    data, controls, _ = generate(100)
    controls["balances"]["1000"] += 1
    assert validate(data, "test.csv", controls)[0]["status"] == "Mismatch"


def test_repeatable():
    result = generate(500)
    assert result == generate(500)
    data, controls, labels = result
    assert labels
    report, groups = validate(data, "test.csv", controls)
    assert report["status"] == "Reconciled"
    assert any(len(line) > 2 for _, line in groups.values())
    assert sum(h["amount"] for h, _ in groups.values()) == controls["debit"]


@pytest.mark.parametrize("amount", ["-1", "1e5", "NaN", "12.111", ""])
def test_precision(amount):
    with pytest.raises(ValueError):
        cents(amount)
    assert cents("0.29") == 29


def spreadsheet(formula=False):
    book = Workbook()
    sheet = book.active
    sheet.append(["ID", *fields[1:]])
    for i in range(2):
        sheet.append(
            [
                "A",
                "2025-01-02",
                "2025-01-02T09:00",
                "A",
                "B",
                "Manual",
                "=2+2" if formula else "Payment",
                "X",
                i + 1,
                "1000" if i else "2000",
                0 if i else 1.21,
                1.21 if i else 0,
            ]
        )
    stream = BytesIO()
    book.save(stream)
    return stream.getvalue()


def test_xlsx():
    r, _ = validate(spreadsheet(), "x.xlsx", mapping={"ID": "journal"})
    assert r["actual"]["debit"] == 121 and not r["issues"]
    with pytest.raises(ValueError):
        validate(spreadsheet(True), "x.xlsx", mapping={"ID": "journal"})


def sample(n=600):
    return [
        dict(
            id=i,
            peer="1000",
            combo="1000 2000",
            amount=10001 + i,
            user="ERP",
            kind="Automated",
            approver="",
            posted="2025-01-02T09:00",
            date="2025-01-02",
            document=str(i),
        )
        for i in range(n)
    ]


def test_indicators():
    rows = sample()
    rows[0].update(
        user="A",
        approver="A",
        posted="2025-01-04T23:00",
        kind="Manual",
        amount=100000000,
        date="2025-01-31",
        combo="1000 2500",
    )
    rows[2].update(document="1", amount=rows[1]["amount"])
    rows[4].update(document="3")
    result, summary = evaluate(rows, Policy())
    assert set(summary["counts"]) == set(catalog)
    assert result[0]["priority"] == 100
    assert result[1]["rules"] == "R005" and result[3]["rules"] == "R006"
    assert result[5]["priority"] == 0
    assert (
        evaluate(rows, Policy(weights={k: 0 for k in catalog}))[0][0]["priority"] == 0
    )


def test_sparse_and_constant():
    for n in (3, 100):
        rows = sample(n)
        for r in rows[:-1]:
            r["amount"] = 10001
        rows[-1]["amount"] = 100000000
        assert "R003" not in evaluate(rows, Policy())[1]["counts"]


@pytest.fixture
def client(monkeypatch):
    url = os.environ.get("TEST_POSTGRES_URL")
    if url:
        namespace = "test_" + uuid.uuid4().hex
        db = create_engine(url, connect_args={"options": "-csearch_path=" + namespace})
        with db.begin() as c:
            c.execute(CreateSchema(namespace))
    else:
        db = create_engine(
            "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
        )
    monkeypatch.setattr(api, "db", db)
    meta.create_all(db)
    with db.begin() as c:
        for key in ("alpha", "beta"):
            c.execute(
                engagements.insert().values(
                    organization=key,
                    name="test",
                    key_hash=hashlib.sha256(key.encode()).hexdigest(),
                )
            )
    try:
        with TestClient(api.app) as client:
            yield client
    finally:
        if url:
            with db.begin() as c:
                c.execute(DropSchema(namespace, cascade=True))
        db.dispose()


def test_workflow(client):
    assert client.get("/api/workspace").status_code == 401
    client.headers["Authorization"] = "Bearer alpha"
    data, controls, _ = generate(50)
    path = "/api/import?filename=test.csv"
    assert (
        client.post(
            path, content=data, headers={"controls": json.dumps(controls)}
        ).json()["report"]["status"]
        == "Reconciled"
    )
    assert client.post(path, content=data).status_code == 422
    analyze = "/api/batches/1/runs"
    assert client.post(analyze, json={}).json() == 1
    assert client.post(analyze, json={"z": 6}).json() == 2
    assert client.get("/api/workspace").json()["runs"][1]["config"]["z"] == 3.5
    base = "/api/runs/1/"
    result = client.get(base + "entries").json()
    assert len(result) == 26 and result[0]["priority"] >= result[-1]["priority"]
    score = "/api/scores/" + str(result[0]["score"])
    assert len(client.get(score).json()["lines"]) >= 2
    decision = dict(status="Selected", note="Trace to invoice")
    assert client.post(score + "/reviews", json=decision).is_success
    assert client.get(base + "entries?queue=true").json()[0]["status"] == "Selected"
    assert client.get(base + "report").json()["reviews"][0]["note"] == decision["note"]
    client.headers["Authorization"] = "Bearer beta"
    assert client.get("/api/workspace").json()["batches"] == []
    for url in (base + "report", base + "entries", score):
        assert client.get(url).status_code == 404
    assert client.post(score + "/reviews", json=decision).status_code == 404
    assert client.post(analyze, json={}).status_code == 404


def test_quarantine(client):
    client.headers["Authorization"] = "Bearer alpha"
    data, controls, _ = generate(100, defect="line")
    assert (
        client.post(
            "/api/import?filename=t.csv",
            content=data,
            headers={"controls": json.dumps(controls)},
        ).json()["report"]["status"]
        == "Invalid"
    )
    assert client.post("/api/batches/1/runs", json={}).status_code == 409
    with api.db.connect() as c:
        assert c.scalar(select(func.count()).select_from(entries)) == 0
