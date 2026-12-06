"""Trained feedback-type classifier: TF-IDF + logistic regression.

Learns from hand-labelled rows (label_type). Star rating, when present, is added as a token
(__rating5) so the model can learn that 1-2 stars lean complaint and 5 stars lean praise.
"""
from __future__ import annotations
from pathlib import Path
import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, precision_recall_fscore_support
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline

LABELS = ["pain_point", "feature_request", "praise", "neutral"]
MODEL_PATH = Path(__file__).resolve().parents[2] / "models" / "classifier.joblib"


def augment(text: str, rating) -> str:
    try:
        if rating is not None and not np.isnan(float(rating)):
            return f"{text} __rating{int(float(rating))}"
    except (TypeError, ValueError):
        pass
    return text


def _prep(texts, ratings=None):
    ratings = ratings if ratings is not None else [None] * len(texts)
    return [augment(t, r) for t, r in zip(texts, ratings)]


def build() -> Pipeline:
    return Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=1, lowercase=True)),
        ("clf", LogisticRegression(max_iter=2000, C=3.0, class_weight="balanced")),
    ])


def train(texts, ratings, labels) -> Pipeline:
    model = build()
    model.fit(_prep(texts, ratings), list(labels))
    return model


def predict(model: Pipeline, texts, ratings=None) -> list[str]:
    return [str(x) for x in model.predict(_prep(texts, ratings))]


def save(model: Pipeline, path: Path = MODEL_PATH) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, path)
    return path


def load(path: Path = MODEL_PATH) -> Pipeline | None:
    return joblib.load(path) if path.exists() else None


def metrics(y_true, y_pred) -> dict:
    p, r, f, _ = precision_recall_fscore_support(
        [y == "pain_point" for y in y_true], [y == "pain_point" for y in y_pred], average="binary", zero_division=0)
    return {"accuracy": round(accuracy_score(y_true, y_pred), 3),
            "macro_f1": round(f1_score(y_true, y_pred, average="macro", zero_division=0), 3),
            "pain_precision": round(p, 3), "pain_recall": round(r, 3), "pain_f1": round(f, 3)}


def cross_val_predict(texts, ratings, labels, folds: int = 5, seed: int = 0) -> list[str]:
    """Out-of-fold predictions: every row is predicted by a model that never saw it."""
    labels = np.array(labels)
    counts = {l: int((labels == l).sum()) for l in set(labels)}
    folds = min(folds, min(counts.values()))
    if folds < 2:
        raise ValueError(f"Need at least 2 examples of every label to cross-validate; got {counts}")
    out = np.empty(len(labels), dtype=object)
    texts, ratings = np.array(texts, dtype=object), np.array(ratings, dtype=object)
    for tr, te in StratifiedKFold(folds, shuffle=True, random_state=seed).split(texts, labels):
        m = train(texts[tr], ratings[tr], labels[tr])
        out[te] = predict(m, texts[te], ratings[te])
    return list(out)
