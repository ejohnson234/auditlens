import json
from io import BytesIO

import numpy as np
import pytest
from openpyxl import load_workbook
from sqlalchemy import select

import api
from analytics import Policy, evaluate
from identity import provision
from ingestion import validate
from reversals import assess
from schema import members, sessions
from simulation import monthly
from test_foundation import client as client
from validation import dataset, evaluate_split, metrics


@pytest.mark.parametrize(
    "defect,status",
    [
        ("line", "Invalid"),
        ("missing", "Mismatch"),
        ("duplicate", "Invalid"),
        (None, "Reconciled"),
    ],
)
def test_extract(defect, status):
    data, c, t = monthly(100, 20, "2026-02", defect=defect)
    r, groups = validate(data, "book.csv", c)
    assert r["status"] == status
    assert len(t) == 4
    assert any(len(lines) == 3 for _, lines in groups.values())
    assert c["chart"]["2500"]["opening"] < 0
    if not defect:
        assert all(x["difference"] == 0 for x in r["trial"])


@pytest.mark.parametrize(
    "field",
    [
        "entity",
        "ledger",
        "period",
        "currency",
        "account",
        "opening",
        "closing",
        "unknown",
    ],
)
def test_controls(field):
    data, c, _ = monthly(20, 20, "2025-01")
    if field in ("opening", "closing"):
        c["chart"]["1000"][field] += 1
    elif field == "account":
        del c["chart"]["6000"]
    elif field == "unknown":
        c["chart"]["NEW"] = {
            "opening": 0,
            "prior": 0,
            "closing": 0,
            "debit": 0,
            "credit": 0,
        }
    else:
        c[field] = dict(entity="XYZ", ledger="GAAP", period="2025-02", currency="CAD")[
            field
        ]
    report, _ = validate(data, "x.csv", c)
    assert report["status"] == (
        "Reconciled"
        if field == "unknown"
        else "Mismatch"
        if field in ("opening", "closing")
        else "Invalid"
    )
    if field == "unknown":
        del c["chart"]["NEW"]["prior"]
        assert validate(data, "x.csv", c)[0]["status"] == "Unverified"


def test_links():
    rows, _ = dataset(50, 1, 1, 0.02)
    orig, release, repeat = rows[-3:]
    assert (
        "Duplicate reversal"
        in assess([repeat], [orig, release])[repeat["id"]]["conditions"]
    )
    trace = assess(rows)
    assert not trace[release["id"]]["conditions"]
    assert "Duplicate reversal" in trace[repeat["id"]]["conditions"]
    partial = dict(release, amount=100, legs=[("2200", 100, 0), ("6000", 0, 100)])
    assert not assess([partial], [orig])[partial["id"]]["conditions"]
    assert assess([partial], [orig], allow_partial=False)[partial["id"]]["conditions"]
    for change in [
        dict(reverses="missing"),
        dict(legs=[("999", 100, 0)]),
        dict(date="2026-03-01"),
        dict(document=""),
    ]:
        assert assess([dict(release, **change)], [orig])[release["id"]]["conditions"]
    assert (
        "Reversal chain"
        in assess([dict(repeat, reverses=release["journal"])], [release])[repeat["id"]][
            "conditions"
        ]
    )


def test_history_and_overlap():
    hist, truth = dataset(100, 50, 0, 0)
    assert truth["analytical"] == {}
    rows, t = dataset(100, 51, 4, 0.03)
    assert max(r["date"] for r in hist) < min(r["date"] for r in rows)
    policy = Policy(version="1.1", mandatory=["R012"])
    rows[0]["posted"] = "2025-05-03T23:00"
    scores, s = evaluate(rows, policy, hist)
    assert (
        sum(f["points"] for f in scores[0]["factors"] if f["code"] in ("R001", "R002"))
        == 12
    )
    assert 40 <= scores[-1]["priority"] <= 100
    assert all(" / " in k for k in s["accounts"])
    a = evaluate_split(rows, hist, t, 51, policy)
    assert a == evaluate_split(rows, hist, t, 51, policy)
    t["analytical"][rows[-1]["journal"]] = ["chain", "repeat reversal"]
    b = evaluate_split(rows, hist, t, 51, policy)
    assert a["positives"] == b["positives"] and b["scenarios"]["chain"]["n"] == 1
    assert a["comparison"] == b["comparison"]
    assert b["sensitivity"]["modern"]["40"]["hours"] == s["high"] / 4
    m = metrics(np.array([1] * 10 + [0] * 90), list(range(100, 0, -1)), np.arange(100))
    assert m["AUC"] == 1 and m["budget"]["50"]["lift"] == 2


def upload(client, entity):
    data, c, _ = monthly(40, 10, "2025-01", entity)
    return client.post(
        "/api/import?filename=book.csv",
        content=data,
        headers={"controls": json.dumps(c)},
    ).json()


def test_isolation_export(client):
    client.headers["Authorization"] = "Bearer alpha"
    for name in ("East", "West"):
        b = upload(client, name)
        assert b["report"]["status"] == "Reconciled"
        rid = client.post(
            f"/api/batches/{b['id']}/runs", json={"version": "1.1"}
        ).json()
        assert rid == b["id"]
    runs = client.get("/api/workspace").json()["runs"]
    assert all(r["summary"]["counts"]["R012"] == 1 for r in runs)
    sid = client.get("/api/runs/1/entries").json()[0]["score"]
    client.post(f"/api/scores/{sid}/reviews", json=dict(status="Selected", note="=2+2"))
    book = load_workbook(BytesIO(client.get("/api/runs/1/xlsx").content))
    assert len(book.sheetnames) == 11 and book["Closing"]["E2"].value == "=B2+C2-D2"
    assert (
        sum(c.value for c in book["Closing"]["C"][1:]) == b["report"]["actual"]["debit"]
    )
    assert book["Investigations"]["E2"].data_type == "s"
    assert book["Detection"]["B2"].value == 1
    client.headers["Authorization"] = "Bearer beta"
    assert client.get("/api/runs/1/xlsx").status_code == 404


def test_members(client):
    client.headers["Authorization"] = "Bearer alpha"
    upload(client, "East")
    client.post("/api/batches/1/runs", json={})
    password = "long test passphrase"
    with api.db.begin() as c:
        for role in ("manager", "reviewer", "reader", "admin"):
            provision(c, 1, role, role, password)
        assert password not in c.scalar(select(members.c.password_hash))
    assert client.get("/api/workspace").status_code == 401

    def auth(name):
        resp = client.post(
            "/api/login", json=dict(engagement=1, username=name, password=password)
        )
        client.headers["Authorization"] = "Bearer " + resp.json()["token"]

    auth("admin")
    request = dict(username="analyst", role="analyst", password=password)
    assert client.post("/api/members", json=request).is_success
    auth("reader")
    assert client.post("/api/members", json=request).status_code == 403
    url = "/api/scores/1/reviews"
    item = dict(
        status="Completed",
        investigator="manager",
        reviewer="reviewer",
        note="checked",
        evidence="invoice-1",
        conclusion="Legitimate",
    )
    assert client.post(url, json=item).status_code == 403
    assert client.get("/api/runs/1/report").status_code == 403
    assert client.post("/api/batches/1/runs", json={}).status_code == 403
    auth("manager")
    assert client.post(url, json=dict(item, reviewer="manager")).status_code == 422
    assert client.post(url, json=item).is_success
    auth("reader")
    assert "details" not in client.get("/api/scores/1").json()["history"][0]
    auth("manager")
    item["status"] = "Closed"
    assert client.post(url, json=item).status_code == 409
    auth("reviewer")
    assert client.post(url, json=item).is_success
    assert client.get("/api/activity").json()[0]["action"] == "Closed"
    assert client.post(url, json=dict(item, status="Reopened")).is_success
    with api.db.begin() as c:
        c.execute(sessions.update().values(expires=0))
    assert client.get("/api/workspace").status_code == 401
    client.headers["Authorization"] = "Bearer beta"
    assert client.get("/api/scores/1").status_code == 404


def test_previous_month(client):
    client.headers["Authorization"] = "Bearer alpha"
    url = "/api/import?filename=scope.csv"

    def post(month, journal, legs, previous=None, entity="East"):
        controls = dict(
            period=month,
            entity=entity,
            ledger="GL",
            currency="CAD",
            source="TB",
            entries=1,
            lines=2,
            previous=previous,
            chart={},
        )
        csv = "journal,date,posted,user,approver,kind,description,document,sequence,account,debit,credit,entity,ledger,currency,period,reverses\n"
        for i, (a, opening, d, c) in enumerate(legs, 1):
            controls["chart"][a] = dict(
                prior=opening,
                opening=opening,
                debit=d,
                credit=c,
                closing=opening + d - c,
            )
            ref = "A" if previous else ""
            csv += f"{journal},{month}-01,{month}-01T09:00,u,v,Manual,Entry,Doc,{i},{a},{d / 100},{c / 100},{entity},GL,CAD,{month},{ref}\n"
        return client.post(url, content=csv, headers={"controls": json.dumps(controls)})

    assert (
        post("2025-01", "A", [("x", 0, 100, 0), ("y", 0, 0, 100)]).json()["report"][
            "status"
        ]
        == "Reconciled"
    )
    legs = [("x", 100, 0, 100), ("y", -100, 100, 0)]
    assert post("2025-02", "B", legs, 1, "West").status_code == 422
    assert post("2025-02", "B", legs, 1).json()["report"]["status"] == "Reconciled"
    assert client.post("/api/batches/2/runs", json={"version": "1.1"}).is_success
    workspace = client.get("/api/workspace").json()
    assert workspace["runs"][0]["summary"]["links"][0]["conditions"] == []
    assert workspace["coverage"][0]["uploads"] == 2
    assert (
        post("2025-02", "C", [("x", 99, 0, 100), ("y", -99, 100, 0)], 1).json()[
            "report"
        ]["status"]
        == "Mismatch"
    )
