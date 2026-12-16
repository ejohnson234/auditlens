import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
} from "recharts";
import {
  ScanSearch,
  LayoutDashboard,
  BookOpen,
  ClipboardCheck,
  Scale,
  FileUp,
  SlidersHorizontal,
  Download,
  LogOut,
  ArrowUpRight,
  ChevronRight,
  Building2,
  ShieldCheck,
  ChevronDown,
  X,
  Play,
  Database,
  CalendarDays,
} from "lucide-react";
import "./style.css";
const nav = [
  "Overview",
  "Journal explorer",
  "Investigations",
  "Reconciliation",
  "Import center",
  "Detection runs",
];
const icons = [
  LayoutDashboard,
  BookOpen,
  ClipboardCheck,
  Scale,
  FileUp,
  SlidersHorizontal,
];
const number = (n: number) => n.toLocaleString("en-US");
const usd = (n: number) =>
  (n / 100).toLocaleString("en-US", { style: "currency", currency: "USD" });
const brand = (
  <div className="brand">
    <ScanSearch size={30} />
    AuditLens
  </div>
);
type Row = Record<string, any>;
export function Schedule({ r }: { r: Row }) {
  return (
    <article>
      <h2>Population reconciliation</h2>
      <p>
        {r.status} · {number(r.rows)} source rows · {r.rejected} rejected rows ·{" "}
        {r.issueCount} issues
      </p>
      {["Invalid", "Mismatch"].includes(r.status) && (
        <p className="warn">
          Batch blocked. No journals posted. Observations reflect parsed rows
          only.
        </p>
      )}
      {r.issues.map((i: Row, k: number) => (
        <p key={k}>
          Row {i.row} · {i.error}
        </p>
      ))}
      {r.schedule.length ? (
        <>
          <p>
            Observed less source · USD, debit positive · account activity
            assumes zero opening balances
          </p>
          <table>
            <thead>
              <tr>
                <th>Control</th>
                <th>Source</th>
                <th>Observed</th>
                <th>Difference</th>
              </tr>
            </thead>
            <tbody>
              {r.schedule.map((s: Row) => {
                const fmt = ["entries", "lines"].includes(s.metric)
                  ? number
                  : usd;
                return (
                  <tr key={s.metric}>
                    <td>{s.metric}</td>
                    <td>{fmt(s.source)}</td>
                    <td>{fmt(s.observed)}</td>
                    <td className={s.difference ? "warn" : ""}>
                      {fmt(s.difference)}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </>
      ) : (
        <p className="warn">
          Source completeness has not been established. Balanced entries alone
          cannot establish completeness.
        </p>
      )}
    </article>
  );
}
export function App() {
  const [key, setKey] = useState(""),
    [data, setData] = useState<Row>(),
    [tab, setTab] = useState(0),
    [bid, setBid] = useState(0),
    [rid, setRid] = useState(0),
    [error, fail] = useState(""),
    [rows, setRows] = useState<Row[]>([]),
    [entry, open] = useState<Row>(),
    [filter, filterBy] = useState<Row>({}),
    [busy, setBusy] = useState(false);
  async function api(path: string, options: RequestInit = {}) {
    const r = await fetch("/api/" + path, {
      ...options,
      headers: { Authorization: "Bearer " + key, ...options.headers },
    });
    const response = await r.json();
    if (!r.ok)
      throw Error(
        typeof response.detail === "string"
          ? response.detail
          : "Check input values",
      );
    return response;
  }
  async function act(task: () => Promise<void>) {
    setBusy(true);
    fail("");
    try {
      await task();
    } catch (e) {
      fail(String(e));
    } finally {
      setBusy(false);
    }
  }
  async function load() {
    setData(await api("workspace"));
  }
  function go(i: number) {
    setTab(i);
    filterBy({});
    open(undefined);
    fail("");
  }
  const batch =
      data?.batches.find((b: Row) => b.id === bid) || data?.batches.at(-1),
    runs = data?.runs.filter((r: Row) => r.batch === batch?.id),
    run = runs?.find((r: Row) => r.id === rid) || runs?.[0],
    s = run?.summary,
    r = batch?.report,
    a = r?.actual;
  useEffect(() => {
    let current = true;
    setRows([]);
    if (run && tab < 3)
      api(
        "runs/" +
          run.id +
          "/entries?" +
          new URLSearchParams({ ...filter, queue: String(tab === 2) }),
      )
        .then((v) => current && setRows(v))
        .catch((e) => current && fail(String(e)));
    return () => {
      current = false;
    };
  }, [run, tab, filter]);
  if (!data)
    return (
      <main className="login">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            act(load);
          }}
        >
          {brand}
          <h1>Engagement access</h1>
          <p>
            Use your local demonstration key from backend/demo.key. Synthetic
            data only.
          </p>
          <input
            required
            type="password"
            aria-label="Access key"
            placeholder="Access key"
            value={key}
            onChange={(e) => setKey(e.target.value.trim())}
          />
          <button disabled={busy}>
            Open workspace <ChevronRight />
          </button>
          <p role="alert">{error}</p>
        </form>
      </main>
    );
  const top = Object.keys(s?.counts || {})
    .sort((a, b) => s.counts[b] - s.counts[a])
    .slice(0, 5);
  async function inspect(item: Row) {
    open({ ...item, ...(await api("scores/" + item.score)) });
  }
  const post = (value: any) => ({
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(value),
  });
  const page = filter.page || 0;
  return (
    <div className="layout">
      <aside>
        {brand}
        <small>ENGAGEMENT</small>
        {nav.map((name, i) => {
          const Icon = icons[i];
          return (
            <button
              key={i}
              className={tab === i ? "active" : ""}
              onClick={() => go(i)}
            >
              <Icon />
              {name}
            </button>
          );
        })}
        <div className="foot">
          <small>DEMO ENVIRONMENT</small>
          <button onClick={() => location.reload()}>
            <LogOut />
            Sign out
          </button>
        </div>
      </aside>
      <main>
        <header>
          <Building2 />
          {data.engagement.organization}
          <ChevronRight />
          {data.engagement.name}
          <span />
          <b className="avatar">DR</b>
        </header>
        <section>
          <div className="line">
            <div>
              <small>JOURNAL ENTRY TESTING</small>
              <h1>{tab === 0 ? "Engagement overview" : nav[tab]}</h1>
            </div>
            <div className="actions">
              {batch && (
                <label className="pick">
                  <Database />
                  <select
                    aria-label="Dataset"
                    value={batch.id}
                    onChange={(e) => {
                      setBid(+e.target.value);
                      setRid(0);
                      go(3);
                    }}
                  >
                    {data.batches.map((b: Row) => (
                      <option key={b.id} value={b.id}>
                        {b.filename} · #{b.id}
                      </option>
                    ))}
                  </select>
                  <ChevronDown />
                </label>
              )}
              {run && (
                <button
                  onClick={() =>
                    act(async () => {
                      const link = document.createElement("a");
                      link.href = URL.createObjectURL(
                        new Blob(
                          [
                            JSON.stringify(
                              await api("runs/" + run.id + "/report"),
                              null,
                              2,
                            ),
                          ],
                          { type: "application/json" },
                        ),
                      );
                      link.download = "auditlens-" + run.id + ".json";
                      link.click();
                      setTimeout(() => URL.revokeObjectURL(link.href), 5000);
                    })
                  }
                >
                  <Download />
                  Export report
                </button>
              )}
            </div>
          </div>
          {busy && <p role="status">Processing…</p>}
          {error && (
            <p role="alert" className="warn">
              {error}
            </p>
          )}
          {r && tab !== 4 && (
            <div className="info">
              <button
                className={r.status === "Reconciled" ? "good" : "warn"}
                onClick={() => go(3)}
              >
                <ShieldCheck />
                {r.status}
              </button>
              {run
                ? "Run #" + run.id + "  ·  Rules v" + run.config.version
                : "No analysis"}{" "}
              {r.status === "Unverified" &&
                " · Source completeness not established"}
            </div>
          )}
          {tab === 4 && (
            <article>
              <h2>Import journal lines</h2>
              <p>
                FY 2025 · USD · CSV or single-sheet XLSX up to 32 MiB. Use
                fictional data only.
              </p>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  const f = new FormData(e.currentTarget);
                  act(async () => {
                    const file = f.get("ledger") as File;
                    const control = f.get("control") as File;
                    const b = await api(
                      "import?filename=" + encodeURIComponent(file.name),
                      {
                        method: "POST",
                        body: file,
                        headers: {
                          controls: control.size
                            ? JSON.stringify(JSON.parse(await control.text()))
                            : "null",
                          mapping: JSON.stringify(
                            JSON.parse(String(f.get("mapping")) || "{}"),
                          ),
                        },
                      },
                    );
                    await load();
                    setBid(b.id);
                    go(3);
                  });
                }}
              >
                <label>
                  Journal file
                  <input
                    name="ledger"
                    required
                    type="file"
                    accept=".csv,.xlsx"
                  />
                </label>
                <label>
                  Optional independent controls in cents (JSON)
                  <input type="file" name="control" accept=".json" />
                </label>
                <label>
                  Column mapping (optional JSON)
                  <input name="mapping" placeholder='{"GL":"account"}' />
                </label>
                <button disabled={busy}>Validate import</button>
              </form>
            </article>
          )}
          {r && tab === 3 && (
            <>
              <Schedule r={r} />
              <p className="hash">SHA-256 · {batch.digest}</p>
              {["Reconciled", "Unverified"].includes(r.status) && (
                <button onClick={() => go(5)}>
                  Configure analysis <ChevronRight />
                </button>
              )}
            </>
          )}
          {batch && tab === 5 && (
            <>
              <article>
                <h2>Run history</h2>
                {runs.map((item: Row) => (
                  <button
                    className="link"
                    key={item.id}
                    onClick={() => {
                      setRid(item.id);
                      go(0);
                    }}
                  >
                    Run #{item.id} · {item.created.replace("T", " ")} ·{" "}
                    {item.summary.flagged} flagged <ArrowUpRight />
                  </button>
                ))}
              </article>
              <article>
                <h2>Detection policy</h2>
                <p>
                  Adjust rule weights or thresholds to create a new run. Set a
                  weight to zero to retain the signal without adding points.
                </p>
                <form
                  key={batch.id + "-" + run?.id}
                  onSubmit={(e) => {
                    e.preventDefault();
                    const f = new FormData(e.currentTarget);
                    act(async () => {
                      const id = await api(
                        "batches/" + batch.id + "/runs",
                        post(JSON.parse(String(f.get("policy")))),
                      );
                      await load();
                      setRid(id);
                      go(0);
                    });
                  }}
                >
                  <div className="split">
                    <textarea
                      aria-label="Policy"
                      name="policy"
                      rows={25}
                      defaultValue={JSON.stringify(
                        run?.config || data.policy,
                        null,
                        2,
                      )}
                    />
                    <div>
                      {Object.keys(data.catalog).map((k) => (
                        <p key={k}>
                          {k} · {data.catalog[k][0]} · {s?.counts[k] || 0}
                        </p>
                      ))}
                    </div>
                  </div>
                  <button
                    disabled={
                      busy || !["Reconciled", "Unverified"].includes(r.status)
                    }
                  >
                    <Play />
                    Run detection
                  </button>
                </form>
              </article>
            </>
          )}
          {tab < 3 && !run && (
            <article>
              No results yet.{" "}
              <button onClick={() => go(batch ? 5 : 4)}>
                {batch ? "Detection runs" : "Import center"}
              </button>
            </article>
          )}
          {tab === 0 && run && (
            <>
              <div className="metrics">
                {[
                  [
                    "Journal entries",
                    number(a.entries),
                    number(a.lines) + " journal lines",
                  ],
                  ["Total debits", usd(a.debit), "Credits " + usd(a.credit)],
                  [
                    "Flagged entries",
                    number(s.flagged),
                    ((100 * s.flagged) / a.entries).toFixed(1) + "% of entries",
                  ],
                  ["High priority", number(s.high), "Score ≥ 40 of 100"],
                ].map(([name, value, sub]) => (
                  <div key={name}>
                    {name}
                    <strong>{value}</strong>
                    <span>{sub}</span>
                  </div>
                ))}
              </div>
              <div className="charts">
                <article>
                  <div className="line">
                    <h2>Journal volume</h2>
                    <span>
                      <CalendarDays /> FY 2025
                    </span>
                  </div>
                  <ResponsiveContainer width="100%" height={210}>
                    <AreaChart
                      data={Object.entries(s.months).map(([m, value]) => ({
                        month: new Date(m + "-01T12:00").toLocaleString("en", {
                          month: "short",
                        }),
                        Entries: value,
                      }))}
                      margin={{ top: 10, right: 16, left: -12 }}
                    >
                      <CartesianGrid vertical={false} strokeDasharray="3 4" />
                      <XAxis
                        dataKey="month"
                        axisLine={false}
                        tickLine={false}
                      />
                      <YAxis axisLine={false} tickLine={false} />
                      <Tooltip />
                      <Area
                        dataKey="Entries"
                        stroke="#087e79"
                        strokeWidth={2.5}
                        fill="#d3f0eb"
                        type="monotone"
                        isAnimationActive={false}
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </article>
                <article>
                  <div className="line">
                    <h2>Top risk indicators</h2>
                    <button className="link" onClick={() => go(5)}>
                      All rules <ArrowUpRight />
                    </button>
                  </div>
                  {top.map((k) => (
                    <button
                      key={k}
                      className="bar"
                      onClick={() => {
                        go(1);
                        filterBy({ rule: k });
                      }}
                    >
                      {data.catalog[k][0]}
                      <b>{number(s.counts[k])}</b>
                      <i
                        style={{
                          width: (100 * s.counts[k]) / s.counts[top[0]] + "%",
                        }}
                      />
                    </button>
                  ))}
                </article>
              </div>
            </>
          )}
          {tab < 3 && run && (
            <article className="listing">
              <div className="line">
                <h2>
                  {tab === 0
                    ? "Highest-priority entries"
                    : tab === 1
                      ? "Journal entries"
                      : "Review queue"}
                </h2>
                {!tab ? (
                  <button className="link" onClick={() => go(1)}>
                    View all entries <ArrowUpRight />
                  </button>
                ) : (
                  <button className="link" onClick={() => filterBy({})}>
                    Reset filters
                  </button>
                )}
              </div>
              {tab > 0 && (
                <div className="actions filters">
                  {["q", "account", "rule", "day", "minimum", "amount"].map(
                    (k, i) => {
                      const title = [
                        "Journal, user, description",
                        "Account",
                        "Rule ID",
                        "Date",
                        "Min score",
                        "Min cents",
                      ][i];
                      return (
                        <input
                          key={k}
                          aria-label={title}
                          placeholder={title}
                          type={i === 3 ? "date" : i > 3 ? "number" : "text"}
                          min="0"
                          value={filter[k] ?? ""}
                          onChange={(e) => {
                            const next = { ...filter, page: 0 } as Row;
                            if (e.target.value) next[k] = e.target.value;
                            else delete next[k];
                            filterBy(next);
                          }}
                        />
                      );
                    },
                  )}
                </div>
              )}
              <div className="scroll">
                <table>
                  <thead>
                    <tr>
                      {[
                        "Journal ID",
                        "Date",
                        "Description",
                        "Posted by",
                        "Amount",
                        "Score",
                        "Status",
                      ].map((h) => (
                        <th key={h}>{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {rows.slice(0, tab ? 25 : 5).map((item) => (
                      <tr
                        key={item.id}
                        onClick={() => act(() => inspect(item))}
                      >
                        <td>
                          <button className="link">{item.journal}</button>
                        </td>
                        <td>{item.date}</td>
                        <td>{item.description}</td>
                        <td>{item.user}</td>
                        <td>{usd(item.amount)}</td>
                        <td>
                          <b
                            className={
                              "score " + (item.priority >= 40 ? "high" : "")
                            }
                          >
                            {item.priority}
                          </b>
                        </td>
                        <td>{item.status || "Not reviewed"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {!rows.length && <p>No matching entries</p>}
              {tab > 0 && (
                <div className="line">
                  <button
                    disabled={!page}
                    onClick={() => filterBy({ ...filter, page: page - 1 })}
                  >
                    Previous
                  </button>
                  Page {page + 1}
                  <button
                    disabled={rows.length < 26}
                    onClick={() => filterBy({ ...filter, page: page + 1 })}
                  >
                    Next
                  </button>
                </div>
              )}
            </article>
          )}
          {run && tab === 0 && (
            <article>
              <h2>Priority distribution</h2>
              <div className="bands">
                {s.bands.map((v: number, i: number) => (
                  <span key={i}>
                    {20 * i}–{i === 4 ? 100 : i * 20 + 19}
                    <strong>{number(v)}</strong>
                  </span>
                ))}
              </div>
              <p>
                Median entry {usd(s.overall.median)} · 95th percentile{" "}
                {usd(s.overall.p95)}
              </p>
            </article>
          )}
          <p>
            Scores guide investigation. Indicators do not establish fraud,
            misstatement or a control deficiency.
          </p>
        </section>
      </main>
      {entry && (
        <dialog
          ref={(node) => {
            if (node && !node.open) node.showModal();
          }}
          onCancel={() => open(undefined)}
        >
          <div className="line">
            <h1>{entry.journal}</h1>
            <button aria-label="Close" onClick={() => open(undefined)}>
              <X />
            </button>
          </div>
          <p>
            {entry.description} · {entry.kind} · {entry.document}
          </p>
          <p>
            {entry.posted} · {entry.user} · Approver{" "}
            {entry.approver || "missing"}
          </p>
          <table>
            <thead>
              <tr>
                <th>Row</th>
                <th>Account</th>
                <th>Debit</th>
                <th>Credit</th>
              </tr>
            </thead>
            <tbody>
              {entry.lines.map((l: Row) => (
                <tr key={l.id}>
                  <td>{l.row}</td>
                  <td>
                    {l.account} {data.accounts[l.account]}
                  </td>
                  <td>{usd(l.debit)}</td>
                  <td>{usd(l.credit)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <h2>Priority · {entry.priority} / 100</h2>
          {entry.factors.map((f: Row) => (
            <div className="factor" key={f.code}>
              <b>
                +{f.points} · {f.code} {data.catalog[f.code][0]}
              </b>
              <p>{f.reason}</p>
            </div>
          ))}
          <p>
            First debit account median{" "}
            {usd(
              s.accounts[entry.lines.find((l: Row) => l.debit).account].median,
            )}{" "}
            · Combined points capped at 100
          </p>
          <h2>Investigation</h2>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const form = e.currentTarget;
              act(async () => {
                await api(
                  "scores/" + entry.score + "/reviews",
                  post(Object.fromEntries(new FormData(form))),
                );
                form.reset();
                await inspect(entry);
                filterBy({ ...filter });
              });
            }}
          >
            <select name="status" aria-label="Status">
              {[
                "Selected",
                "In review",
                "Evidence requested",
                "Completed",
                "Closed",
              ].map((x) => (
                <option key={x}>{x}</option>
              ))}
            </select>
            <textarea
              name="note"
              required
              aria-label="Note"
              placeholder="Selection rationale, evidence or conclusion"
            />
            <button disabled={busy}>Save decision</button>
          </form>
          {error && <p role="alert">{error}</p>}
          {entry.history.map((h: Row) => (
            <p key={h.id}>
              <b>{h.status}</b> · {h.actor} · {h.created}
              <br />
              {h.note}
            </p>
          ))}
        </dialog>
      )}
    </div>
  );
}
if (document.getElementById("root"))
  createRoot(document.getElementById("root")!).render(<App />);
