import type { ErrorSample, Validation } from "../types";

const pct = (v: number) => `${Math.round(v * 100)}%`;

function Metric({ label, value }: { label: string; value: number }) {
  return <div className="stat"><div className="top">{label}</div><strong>{pct(value)}</strong></div>;
}

function Errors({ title, rows }: { title: string; rows?: ErrorSample[] }) {
  if (!rows?.length) return null;
  return (
    <div className="panel">
      <h3>{title}</h3><p className="sub">Where the rules disagreed with the hand labels</p>
      <table className="tbl">
        <thead><tr><th>Feedback</th><th>Expected</th><th>Got</th></tr></thead>
        <tbody>{rows.map((r) => <tr key={r.text}><td>{r.text}</td><td>{r.expected}</td><td>{r.got}</td></tr>)}</tbody>
      </table>
    </div>
  );
}

export default function ValidationPanel({ v }: { v: Validation | null }) {
  if (!v) return <div className="panel empty">
    <h3>No hand labels in this file</h3>
    <p>Accuracy can only be measured when the imported file has a <code>label_type</code> column filled in by hand
      (pain_point, feature_request, praise or neutral). Your team's <code>labelled.csv</code> will work.
      To see how this tab looks right now, import <code>backend/data/heldout_eval.csv</code> or click Load demo data.</p>
  </div>;
  const g = v.feature_grouping;
  return (
    <div className="stack">
      <p className="sub">Measured on {v.labelled_rows} hand-labelled rows.</p>
      <h3 className="h3">Pain-point detection</h3>
      <div className="stats three">
        <Metric label="Precision" value={v.pain_point_detection.precision} />
        <Metric label="Recall" value={v.pain_point_detection.recall} />
        <Metric label="F1 score" value={v.pain_point_detection.f1} />
      </div>
      <h3 className="h3">Classification and themes</h3>
      <div className="stats three">
        <Metric label="Feedback-type accuracy" value={v.type_accuracy} />
        {v.theme_accuracy !== undefined && <Metric label="Theme accuracy" value={v.theme_accuracy} />}
      </div>
      {g && (<>
        <h3 className="h3">Feature grouping</h3>
        <div className="stats three">
          <Metric label="Pairwise precision" value={g.pairwise_precision} />
          <Metric label="Pairwise recall" value={g.pairwise_recall} />
          <Metric label="Adjusted Rand index" value={g.adjusted_rand_index} />
        </div>
        <p className="hint">Found {g.found_groups} groups; the labels contain {g.true_groups}.</p>
      </>)}
      <Errors title="Misclassified feedback" rows={v.type_errors} />
      <Errors title="Wrong themes" rows={v.theme_errors} />
    </div>
  );
}
