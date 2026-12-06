import type { Insights } from "../types";

const COLORS = ["#655bd7", "#e66d66", "#16a477", "#e7a23b", "#3b82c4", "#8a8fa3", "#b8579b"];
const STATUS_LABEL = { rising: "Rising", falling: "Falling", stable: "Stable", new: "New" } as const;

export default function Trends({ trends }: { trends: Insights["trends"] }) {
  const { weeks, series } = trends.weekly;
  const unit = trends.weekly.unit ?? "week";
  const window = trends.window ?? 4;
  const names = Object.keys(series);
  if (!weeks.length) return <div className="panel empty">Not enough dated feedback to show trends.</div>;
  const W = 640, H = 220, P = 28;
  const max = Math.max(1, ...names.flatMap((n) => series[n]));
  const x = (i: number) => P + (i * (W - 2 * P)) / Math.max(1, weeks.length - 1);
  const y = (v: number) => H - P - (v / max) * (H - 2 * P);
  return (
    <div className="stack">
      <div className="panel">
        <h3>{unit === "month" ? "Monthly" : "Weekly"} mentions by theme</h3><p className="sub">Pain-point volume per {unit}</p>
        <div className="scroll">
          <svg viewBox={`0 0 ${W} ${H}`} className="chart" role="img" aria-label="Pain-point mentions by theme over time">
            {[0, 0.5, 1].map((f) => <line key={f} x1={P} x2={W - P} y1={y(max * f)} y2={y(max * f)} stroke="#e9edf4" />)}
            {names.map((n, k) => (
              <polyline key={n} fill="none" stroke={COLORS[k % COLORS.length]} strokeWidth="2"
                points={series[n].map((v, i) => `${x(i)},${y(v)}`).join(" ")} />
            ))}
            <text x={P} y={H - 6} fontSize="10" fill="#8792a5">{weeks[0]}</text>
            <text x={W - P} y={H - 6} fontSize="10" fill="#8792a5" textAnchor="end">{weeks[weeks.length - 1]}</text>
          </svg>
        </div>
        <div className="legend row-legend">
          {names.map((n, k) => <span key={n}><i className="dot" style={{ background: COLORS[k % COLORS.length] }} />{n}</span>)}
        </div>
      </div>
      <div className="panel">
        <h3>Movers</h3><p className="sub">Last {window} {unit}s compared with the {window} {unit}s before</p>
        <table className="tbl">
          <thead><tr><th>Theme</th><th>Status</th><th>Recent</th><th>Prior</th><th>Change</th></tr></thead>
          <tbody>
            {trends.movers.map((m) => (
              <tr key={m.theme}>
                <td><b>{m.theme}</b></td>
                <td><span className={`tag st-${m.status}`}>{STATUS_LABEL[m.status]}</span></td>
                <td>{m.recent}</td><td>{m.prior}</td>
                <td>{m.change_pct === null ? "n/a" : `${m.change_pct > 0 ? "+" : ""}${m.change_pct}%`}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
