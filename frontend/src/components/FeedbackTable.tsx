import { useState } from "react";
import type { FeedbackRow } from "../types";

export default function FeedbackTable({ rows }: { rows: FeedbackRow[] }) {
  const [type, setType] = useState("all");
  const [q, setQ] = useState("");
  const shown = rows.filter((r) => (type === "all" || r.type === type) && r.text.toLowerCase().includes(q.toLowerCase()));
  return (
    <div className="panel">
      <div className="filters">
        <input placeholder="Search feedback" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search feedback" />
        <select value={type} onChange={(e) => setType(e.target.value)} aria-label="Filter by type">
          {["all", "pain_point", "feature_request", "praise", "neutral"].map((t) => <option key={t} value={t}>{t.replace("_", " ")}</option>)}
        </select>
      </div>
      <p className="sub">{shown.length} of {rows.length} records</p>
      <div className="scroll">
        <table className="tbl">
          <thead><tr><th>ID</th><th>Date</th><th>Feedback</th><th>Type</th><th>Theme</th></tr></thead>
          <tbody>
            {shown.slice(0, 200).map((r) => (
              <tr key={r.id}><td>{r.id}</td><td>{r.date}</td><td>{r.text}</td>
                <td><span className={`tag t-${r.type}`}>{r.type.replace("_", " ")}</span></td><td>{r.theme}</td></tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
