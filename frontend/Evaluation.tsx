import React, { useState } from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  ResponsiveContainer,
  Tooltip,
  CartesianGrid,
} from "recharts";
type Row = Record<string, any>;
const pct = (v: number) => (v * 100).toFixed(2) + "%";
export function Grid({
  headers,
  rows,
}: {
  headers: string[];
  rows: React.ReactNode[][];
}) {
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            {headers.map((h) => (
              <th key={h}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>
              {r.map((v, j) => (
                <td key={j}>{v}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
export function Evaluation({ result }: { result: Row }) {
  const [index, choose] = useState(0),
    [model, select] = useState("modern");
  const trial = result.trials[index].holdout,
    m = trial.comparison[model];
  const pairs = (r: Row) => Object.entries(r);
  return (
    <>
      <article>
        <div className="line">
          <h2>Synthetic holdouts · {result.trials.length} experiments</h2>
          <button
            onClick={() => {
              const a = document.createElement("a");
              a.href = URL.createObjectURL(
                new Blob([JSON.stringify(result)], {
                  type: "application/json",
                }),
              );
              a.download = result.id + ".json";
              a.click();
              setTimeout(() => URL.revokeObjectURL(a.href), 5000);
            }}
          >
            Download results
          </button>
        </div>
        <p>
          {result.id} · {result.dataset} · {result.created} · Synthetic labels
          only. No engagement findings.
        </p>
        <details>
          <summary>Reference periods and scoring parameters</summary>
          <pre className="scroll">
            {JSON.stringify([result.periods, result.policy], null, 2)}
          </pre>
        </details>
        <p>
          Mean performance across seeds · AP is average precision. SD and
          percentiles describe simulation variability.
        </p>
        <Grid
          headers={[
            "Ranking",
            "ROC AUC",
            "AP",
            "AP SD",
            "AP p10 – p90",
            "Precision @ 100",
          ]}
          rows={Object.keys(trial.comparison).map((k) => {
            const a = result.summary[k + " AP"];
            return [
              k,
              result.summary[k + " AUC"].mean.toFixed(4),
              a.mean.toFixed(4),
              a.sd?.toFixed(4),
              pct(a.p10) + " – " + pct(a.p90),
              result.summary[k + " precision@100"]
                ? pct(result.summary[k + " precision@100"].mean)
                : "—",
            ];
          })}
        />
      </article>
      <article>
        <div className="line">
          <h2>Precision and recall</h2>
          <div className="actions">
            <select
              aria-label="Holdout seed"
              value={index}
              onChange={(e) => choose(+e.target.value)}
            >
              {result.trials.map((t: Row, i: number) => (
                <option key={i} value={i}>
                  Seed {t.holdout.seed}
                </option>
              ))}
            </select>
            <select
              aria-label="Ranking"
              value={model}
              onChange={(e) => select(e.target.value)}
            >
              {Object.keys(trial.comparison).map((k) => (
                <option key={k}>{k}</option>
              ))}
            </select>
          </div>
        </div>
        <p>
          {trial.positives} labeled entries in {trial.entries} · Precision on
          vertical axis · Legacy and modern rank correlation{" "}
          {trial.rankCorrelation?.toFixed(3)}
        </p>
        <ResponsiveContainer width="100%" height={230}>
          <LineChart
            data={m.curve.map(([recall, precision]: number[]) => ({
              recall,
              precision,
            }))}
          >
            <CartesianGrid strokeDasharray="4 4" />
            <XAxis type="number" dataKey="recall" domain={[0, 1]} />
            <YAxis domain={[0, 1]} />
            <Tooltip />
            <Line
              dataKey="precision"
              dot={false}
              stroke="#087e76"
              strokeWidth={2}
              isAnimationActive={false}
            />
          </LineChart>
        </ResponsiveContainer>
        <h2>Review budget</h2>
        <p>
          15 minutes per entry. Lift compares precision with label prevalence.
        </p>
        <Grid
          headers={["Reviews", "Hits", "Precision", "Recall", "Lift", "Hours"]}
          rows={pairs(m.budget).map(([k, v]) => [
            k,
            v.recovered,
            pct(v.precision),
            pct(v.recall),
            v.lift.toFixed(2),
            v.hours,
          ])}
        />
      </article>
      <article>
        <h2>Threshold sensitivity · both policies</h2>
        <Grid
          headers={[
            "Policy",
            "Minimum",
            "Reviews",
            "Hits",
            "Unlabeled",
            "Precision",
            "Recall",
            "F1",
            "Hours",
          ]}
          rows={pairs(trial.sensitivity).flatMap(([k, t]) =>
            pairs(t).map(([x, v]) => [
              k,
              x,
              v.selected,
              v.recovered,
              v.fp,
              pct(v.precision),
              pct(v.recall),
              pct(v.f1),
              v.hours,
            ]),
          )}
        />
      </article>
      <article>
        <h2>Scenario recovery at 40 points</h2>
        <Grid
          headers={["Scenario", "Examples", "Legacy", "Modern"]}
          rows={pairs(trial.scenarios).map(([k, v]) => [
            k,
            v.n,
            pct(v.legacy),
            pct(v.modern),
          ])}
        />
        <details>
          <summary>Rule overlap and modern score distribution</summary>
          <Grid
            headers={["Pair", "Shared entries"]}
            rows={pairs(trial.overlap)}
          />
          <Grid headers={["Points", "Entries"]} rows={pairs(trial.histogram)} />
        </details>
      </article>
    </>
  );
}
