import type { Insights } from "../types";

const SENT_COLORS: Record<string, string> = { positive: "#16a477", neutral: "#e7a23b", negative: "#e66d66" };

export function StatCards({ s }: { s: Insights["summary"] }) {
  const items = [
    ["Feedback analysed", s.total, `${s.date_from} to ${s.date_to}`],
    ["Pain points", s.pain_points, "Problems customers report"],
    ["Feature requests", s.feature_requests, "Ideas and asks"],
    ["Themes detected", s.themes_detected, "Recurring pain-point topics"],
  ] as const;
  return (
    <div className="stats">
      {items.map(([label, value, hint]) => (
        <div className="stat" key={label}><div className="top">{label}</div><strong>{value}</strong><small>{hint}</small></div>
      ))}
    </div>
  );
}

export function SentimentDonut({ sentiment }: { sentiment: Insights["sentiment"] }) {
  const total = Object.values(sentiment).reduce((a, b) => a + b, 0) || 1;
  let acc = 0;
  const stops = ["positive", "neutral", "negative"].map((k) => {
    const from = acc; acc += ((sentiment[k] ?? 0) / total) * 100;
    return `${SENT_COLORS[k]} ${from}% ${acc}%`;
  });
  return (
    <div className="panel">
      <h3>Sentiment</h3><p className="sub">Share of feedback by tone</p>
      <div className="sentiment">
        <div className="donut" style={{ background: `conic-gradient(${stops.join(",")})` }}><div><b>{total}</b><small>total</small></div></div>
        <div className="legend">
          {["positive", "neutral", "negative"].map((k) => (
            <span key={k}><i className="dot" style={{ background: SENT_COLORS[k] }} />{k}<b>{sentiment[k] ?? 0}</b></span>
          ))}
        </div>
      </div>
    </div>
  );
}

export function ThemeBars({ themes }: { themes: Insights["themes"] }) {
  const max = Math.max(1, ...themes.map((t) => t.mentions));
  return (
    <div className="panel">
      <h3>Top pain-point themes</h3><p className="sub">Mentions per theme across all sources</p>
      {themes.map((t) => (
        <div className="theme" key={t.theme}>
          <b>{t.theme}</b><div className="track"><i style={{ width: `${(t.mentions / max) * 100}%` }} /></div><small>{t.mentions}</small>
        </div>
      ))}
    </div>
  );
}
