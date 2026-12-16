"""Export numeric integer cents. Imported strings always use Excel text cells."""

import json
from datetime import UTC, datetime
from io import BytesIO

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter


def build(payload, selected):
    book = Workbook()
    book.remove(book.active)

    def sheet(name, header, rows):
        ws = book.create_sheet(name)
        ws.freeze_panes = "B2"
        for index, values in enumerate([header, *rows], 1):
            ws.append(values)
            for cell in next(
                ws.iter_rows(min_row=index, max_row=index, max_col=len(header))
            ):
                if isinstance(cell.value, str):
                    cell.value = ILLEGAL_CHARACTERS_RE.sub("", cell.value)
                    cell.data_type = "s"
                elif isinstance(cell.value, int):
                    if abs(cell.value) >= 10**15:
                        raise ValueError("Excel precision limit exceeded")
                    cell.number_format = '#,##0;[Red](#,##0);"-"'
                if cell.row == 1:
                    cell.font = Font(color="FFFFFF", bold=True)
                    cell.fill = PatternFill("solid", fgColor="183F53")
                elif cell.value in ("Mismatch", "Unverified", "Invalid"):
                    cell.fill = PatternFill("solid", fgColor="FFDEBB")
        for i, h in enumerate(header, 1):
            ws.column_dimensions[get_column_letter(i)].width = max(
                len(h) + 4,
                45 if h in ("Note", "Description", "Value", "Evidence") else 21,
            )
        ws.auto_filter.ref = ws.dimensions
        return ws

    src = payload["source"]
    r = src["report"]
    run = payload["run"]
    trial = r.get("trial", [])
    sheet(
        "Engagement",
        ["Field", "Value"],
        list(
            dict(
                **payload["engagement"],
                prepared=datetime.now(UTC).isoformat(),
                status=r["status"],
            ).items()
        ),
    )
    sheet(
        "Population",
        ["Field", "Value"],
        list(
            dict(
                file=src["filename"], sha256=src["digest"], **r.get("scope", {})
            ).items()
        )
        + [(k, v) for k, v in r["actual"].items() if k != "balances"],
    )
    sheet(
        "Opening",
        ["Account", "Opening cents", "Prior cents"],
        [(t["account"], t["control"]["opening"], t["control"]["prior"]) for t in trial],
    )
    sheet("Activity", ["Account", "Net cents"], list(r["actual"]["balances"].items()))
    ws = sheet(
        "Closing",
        [
            "Account",
            "Opening",
            "Debit",
            "Credit",
            "Calculated",
            "Source",
            "Difference",
            "Status",
        ],
        [
            (
                t["account"],
                t["control"]["opening"],
                t["debit"],
                t["credit"],
                t["calculated"],
                t["control"]["closing"],
                t["difference"],
                t["status"],
            )
            for t in trial
        ],
    )
    for i, t in enumerate(trial, 2):
        if t["calculated"] is not None:
            ws[f"E{i}"] = f"=B{i}+C{i}-D{i}"
        if t["difference"] is not None:
            ws[f"G{i}"] = f"=E{i}-F{i}"
    sheet(
        "Exceptions",
        ["Row or account", "Description"],
        [(i["row"], i["error"]) for i in r["issues"]]
        + [
            (t["account"], ", ".join(t["issues"] + t["missing"]))
            for t in trial
            if t["status"] != "Reconciled"
        ]
        + ([("Population", r["status"])] if r["status"] != "Reconciled" else []),
    )
    sheet(
        "Detection",
        ["Field", "Value"],
        [
            ("Run", run["id"]),
            ("Created", str(run["created"])),
            ("Policy", json.dumps(run["config"])),
        ],
    )
    sheet("Indicators", ["Rule", "Count"], list(run["summary"]["counts"].items()))
    sheet(
        "Priority selections",
        ["Journal", "Date", "Amount cents", "Priority", "Rules"],
        [tuple(x) for x in selected],
    )
    sheet(
        "Investigations",
        ["Journal", "Actor", "Timestamp", "Status", "Note", "Evidence", "Conclusion"],
        [
            (
                v["journal"],
                v["actor"],
                str(v["created"]),
                v["status"],
                v["note"],
                (v["details"] or {}).get("evidence"),
                (v["details"] or {}).get("conclusion"),
            )
            for v in payload["reviews"]
        ],
    )
    sheet(
        "Methodology",
        ["Topic", "Description"],
        [
            ("Scope", payload["limitations"]),
            (
                "Units",
                "Integer cents, debit positive. Blank trial schedules indicate legacy activity only.",
            ),
            (
                "Selection",
                "Priority at or above " + str(run["summary"].get("threshold", 40)),
            ),
        ],
    )
    out = BytesIO()
    book.save(out)
    return out.getvalue()
