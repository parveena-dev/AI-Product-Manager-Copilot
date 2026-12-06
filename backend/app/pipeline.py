"""Milestone 2 pipeline: ingested DataFrame -> insights dict (what the dashboard shows)."""
from __future__ import annotations
import pandas as pd
from .nlp.text import sentiment
from .nlp.classifier import classify_all
from .nlp import embeddings
from .nlp.themes import extract_themes, taxonomy_theme
from .nlp.pain_points import summarize_pain_points
from .nlp.features import cluster_requests
from .nlp.trends import weekly_counts, classify_trends, default_window
from .validation import validate_against_labels


def analyze(df: pd.DataFrame) -> dict:
    df = df.copy()
    df["sentiment"] = df["text"].map(sentiment)
    ratings = pd.to_numeric(df["rating"], errors="coerce").tolist() if "rating" in df.columns else None
    df["type"], classifier_used = classify_all(df["text"].tolist(), ratings)

    # pain points get full theme extraction; praise only gets known topics (so it never pollutes pain themes)
    df["theme"] = "-"
    pain = df["type"] == "pain_point"
    praise = df["type"] == "praise"
    if pain.any():
        df.loc[pain, "theme"] = extract_themes(df.loc[pain, "text"].tolist())
    if praise.any():
        df.loc[praise, "theme"] = [taxonomy_theme(t) or "General praise" for t in df.loc[praise, "text"]]

    ids, feature_clusters = cluster_requests(df)
    df["feature_cluster"] = ids.reindex(df.index)

    pain_df = df[df["type"] == "pain_point"]
    theme_counts = (pain_df.groupby("theme").size().sort_values(ascending=False))
    weekly = weekly_counts(pain_df, theme_counts.index.tolist()) if len(pain_df) else {"weeks": [], "series": {}}

    insights = {
        "summary": {
            "total": int(len(df)),
            "pain_points": int((df["type"] == "pain_point").sum()),
            "feature_requests": int((df["type"] == "feature_request").sum()),
            "praise": int((df["type"] == "praise").sum()),
            "themes_detected": int(theme_counts.size),
            "date_from": df["date"].min().date().isoformat(),
            "date_to": df["date"].max().date().isoformat(),
            "classifier": classifier_used,
            "embeddings": embeddings.backend(),
        },
        "sentiment": {k: int(v) for k, v in df["sentiment"].value_counts().items()},
        "themes": [{"theme": t, "mentions": int(n)} for t, n in theme_counts.items()],
        "pain_points": summarize_pain_points(df),
        "feature_clusters": feature_clusters,
        "trends": {"weekly": weekly, "movers": classify_trends(weekly) if weekly["weeks"] else [],
                   "window": default_window(weekly)},
        "feedback": [
            {"id": int(r.id), "date": r.date.date().isoformat(), "source": r.source, "text": r.text,
             "type": r.type, "sentiment": r.sentiment, "theme": r.theme,
             "feature_cluster": None if pd.isna(r.feature_cluster) else int(r.feature_cluster)}
            for r in df.itertuples()
        ],
        "validation": validate_against_labels(df),
    }
    return insights
