"""Customer pain-point identification: rank themes by how much negative evidence they carry."""
from __future__ import annotations
import pandas as pd


def summarize_pain_points(df: pd.DataFrame, top_n: int = 6) -> list[dict]:
    pain = df[df["type"] == "pain_point"]
    if pain.empty:
        return []
    out = []
    total_pain = len(pain)
    for theme, grp in pain.groupby("theme"):
        # representative quote = the most "central" one: shortest text among the most common wording
        quotes = grp["text"].value_counts().index.tolist()
        out.append({
            "theme": theme,
            "mentions": int(len(grp)),
            "share_of_pain_points": round(len(grp) / total_pain * 100, 1),
            "sources": sorted(grp["source"].unique().tolist()),
            "example_quotes": quotes[:3],
            "evidence_ids": [int(i) for i in grp["id"].head(10)],
            "severity": "high" if len(grp) / total_pain >= 0.25 else "medium" if len(grp) / total_pain >= 0.12 else "low",
        })
    out.sort(key=lambda d: d["mentions"], reverse=True)
    return out[:top_n]
