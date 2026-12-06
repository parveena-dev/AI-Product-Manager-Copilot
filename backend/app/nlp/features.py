"""Feature request extraction + consolidation (clustering similar requests).

Uses agglomerative clustering with a cosine-distance threshold, so the number
of groups is discovered, not guessed. The embedding backend (TF-IDF or
sentence-transformers) is chosen in embeddings.py.
"""
from __future__ import annotations
import re
import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering
from . import embeddings

LEADS = re.compile(r"^(please|can you|could you|would love( to have)?|i wish( i could)?|it would be (great|nice|helpful)( to( have)?)?|we need( the ability)?( to)?|add)\b[\s,]*", re.I)
# light synonym folding so TF-IDF (which only sees words) can match paraphrases
SYNONYMS = [(r"\bdark (theme|mode)\b", "darkmode"), (r"\bdownload\b", "export"), (r"\bsync\b", "integration"),
            (r"\b(rest )?api\b|\bendpoints?\b|\bprogrammatic(ally)?\b", "api"),
            (r"\bsegments?\b|\bcustomer (type|segment)s?\b|\buser segment\b", "segment"),
            (r"\bticket(s)?\b|\bstories\b", "ticket")]
FILLER = {"add", "option", "ability", "would", "love", "great", "nice", "helpful", "wish", "need",
          "able", "like", "support", "let", "us", "please", "want", "feature", "page", "team"}


def normalize_request(text: str) -> str:
    t = text.strip().rstrip(".!?")
    prev = None
    while prev != t:            # strip stacked lead-ins: "Please add ..." -> "export ..."
        prev, t = t, LEADS.sub("", t)
    t = t.lower()
    for pat, rep in SYNONYMS:
        t = re.sub(pat, rep, t)
    return re.sub(r"\s+", " ", t)


def cluster_requests(df: pd.DataFrame, distance_threshold: float | None = None) -> tuple[pd.Series, list[dict]]:
    """Returns (cluster id per feature-request row, cluster summaries)."""
    fr = df[df["type"] == "feature_request"]
    if fr.empty:
        return pd.Series(dtype="Int64"), []
    norm = [normalize_request(t) for t in fr["text"]]
    emb = embeddings.embed(norm, stop_words=FILLER)
    if distance_threshold is None:
        distance_threshold = embeddings.default_threshold()
    # requests like "Please add" have no words left after cleaning (zero vector): cosine clustering
    # cannot place them, so they go into one "general requests" bucket instead of crashing
    usable = np.linalg.norm(emb, axis=1) > 1e-9
    labels = np.full(len(fr), -1)
    if usable.sum() >= 2:
        labels[usable] = AgglomerativeClustering(n_clusters=None, metric="cosine", linkage="average",
                                                 distance_threshold=distance_threshold).fit_predict(emb[usable])
    elif usable.sum() == 1:
        labels[usable] = 0
    generic_id = None
    if (~usable).any():
        generic_id = int(labels.max()) + 1
        labels[~usable] = generic_id
    ids = pd.Series(labels, index=fr.index, name="feature_cluster")

    clusters = []
    for c in sorted(set(labels)):
        members = fr[ids == c]
        mpos = [fr.index.get_loc(i) for i in members.index]
        centroid = emb[mpos].mean(axis=0)
        # representative = member closest to the centroid
        rep_pos = mpos[int(np.argmin(np.linalg.norm(emb[mpos] - centroid, axis=1)))]
        weekly = members.groupby(members["date"].dt.to_period("W").dt.start_time).size()
        clusters.append({
            "cluster_id": int(c),
            "title": ("General requests (no specific feature named)" if c == generic_id
                      else fr.iloc[rep_pos]["text"].rstrip(".")),
            "requests": int(len(members)),
            "unique_sources": int(members["source"].nunique()),
            "example_texts": members["text"].drop_duplicates().head(3).tolist(),
            "evidence_ids": [int(i) for i in members["id"].head(10)],
            "first_seen": members["date"].min().date().isoformat(),
            "last_seen": members["date"].max().date().isoformat(),
        })
    clusters.sort(key=lambda d: d["requests"], reverse=True)
    return ids, clusters
