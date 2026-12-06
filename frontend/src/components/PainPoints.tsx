import type { PainPoint } from "../types";

export default function PainPoints({ items }: { items: PainPoint[] }) {
  if (!items.length) return <div className="panel empty">No pain points found in this data.</div>;
  return (
    <div className="stack">
      {items.map((p) => (
        <div className="panel" key={p.theme}>
          <div className="panelhead">
            <h3>{p.theme}</h3>
            <span className={`tag sev-${p.severity}`}>{p.severity} severity</span>
          </div>
          <p className="sub">{p.mentions} mentions · {p.share_of_pain_points}% of all pain points · from {p.sources.join(", ")}</p>
          <ul className="quotes">{p.example_quotes.map((q) => <li key={q}>“{q}”</li>)}</ul>
          <p className="hint">Evidence IDs: {p.evidence_ids.join(", ")}</p>
        </div>
      ))}
    </div>
  );
}
