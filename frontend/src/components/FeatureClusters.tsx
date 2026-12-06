import type { FeatureCluster } from "../types";

export default function FeatureClusters({ items }: { items: FeatureCluster[] }) {
  if (!items.length) return <div className="panel empty">No feature requests found in this data.</div>;
  const max = Math.max(...items.map((c) => c.requests));
  return (
    <div className="stack">
      {items.map((c) => (
        <div className="panel" key={c.cluster_id}>
          <div className="panelhead"><h3>{c.title}</h3><span className="pill">{c.requests} requests</span></div>
          <div className="track wide"><i style={{ width: `${(c.requests / max) * 100}%` }} /></div>
          <p className="sub">{c.unique_sources} source(s) · first seen {c.first_seen} · last seen {c.last_seen}</p>
          <ul className="quotes">{c.example_texts.map((t) => <li key={t}>{t}</li>)}</ul>
        </div>
      ))}
    </div>
  );
}
