"""Trend analysis: weekly volume per theme + rising/falling detection."""
from __future__ import annotations
import numpy as np
import pandas as pd


def choose_unit(df: pd.DataFrame) -> str:
    """Weeks for short date ranges (up to ~5 months), months for longer ones."""
    span = (df["date"].max() - df["date"].min()).days
    return "week" if span <= 150 else "month"


def weekly_counts(df: pd.DataFrame, themes: list[str]) -> dict:
    """Counts per time bucket. (Name kept for compatibility; buckets are weeks or months, see "unit".)"""
    d = df.copy()
    unit = choose_unit(d)
    if unit == "week":
        d["bucket"] = d["date"].dt.to_period("W").dt.start_time
        buckets = pd.date_range(d["bucket"].min(), d["bucket"].max(), freq="7D")
    else:
        d["bucket"] = d["date"].dt.to_period("M").dt.start_time
        buckets = pd.date_range(d["bucket"].min(), d["bucket"].max(), freq="MS")
    out = {"weeks": [w.date().isoformat() for w in buckets], "series": {}, "unit": unit}
    for th in themes:
        s = d[d["theme"] == th].groupby("bucket").size().reindex(buckets, fill_value=0)
        out["series"][th] = [int(v) for v in s.values]
    return out


def default_window(weekly: dict) -> int:
    return 4 if weekly.get("unit", "week") == "week" else 3


def classify_trends(weekly: dict, window: int | None = None, min_mentions: int = 4) -> list[dict]:
    """Compare the last `window` buckets (weeks or months) with the `window` before; add a regression slope."""
    window = window or default_window(weekly)
    results = []
    for theme, vals in weekly["series"].items():
        v = np.array(vals, dtype=float)
        if v.sum() < min_mentions:
            continue
        recent, prior = v[-window:].sum(), v[-2 * window:-window].sum() if len(v) >= 2 * window else v[:-window].sum()
        change = None if prior == 0 else float(round((recent - prior) / prior * 100, 1))
        slope = float(np.polyfit(np.arange(len(v)), v, 1)[0]) if len(v) > 2 else 0.0
        if prior == 0 and recent > 0:
            status = "new"
        elif change is not None and change >= 25 and slope > 0:
            status = "rising"
        elif change is not None and change <= -25 and slope < 0:
            status = "falling"
        else:
            status = "stable"
        results.append({"theme": theme, "recent": int(recent), "prior": int(prior),
                        "change_pct": change, "slope_per_week": round(slope, 2), "status": status})
    order = {"rising": 0, "new": 1, "falling": 2, "stable": 3}
    return sorted(results, key=lambda r: (order[r["status"]], -r["recent"]))
