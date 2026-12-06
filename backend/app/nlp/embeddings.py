"""One place that decides how text becomes vectors.

  EMBEDDINGS=tfidf (default)  word-based, offline, instant
  EMBEDDINGS=st               sentence-transformers (pretrained, understands paraphrases)
                              pip install -r requirements-ml.txt  (first run downloads ~90 MB)

Cosine-distance thresholds mean different things per backend, so each has its own default
(override with CLUSTER_THRESHOLD).
"""
from __future__ import annotations
import os
from typing import Callable
import numpy as np

_CUSTOM: Callable[[list[str]], np.ndarray] | None = None   # tests can inject a fake embedder
_ST_MODEL = None
DEFAULT_THRESHOLDS = {"tfidf": 0.9, "st": 0.45}


def backend() -> str:
    return "custom" if _CUSTOM else os.getenv("EMBEDDINGS", "tfidf").lower()


def set_embedder(fn: Callable[[list[str]], np.ndarray] | None) -> None:
    global _CUSTOM
    _CUSTOM = fn


def default_threshold() -> float:
    if os.getenv("CLUSTER_THRESHOLD"):
        return float(os.environ["CLUSTER_THRESHOLD"])
    return DEFAULT_THRESHOLDS.get(backend(), 0.45 if backend() == "custom" else 0.9)


def embed(texts: list[str], stop_words: set[str] | None = None) -> np.ndarray:
    """Returns a dense, L2-normalised matrix: one row per text."""
    if _CUSTOM:
        return np.asarray(_CUSTOM(texts), dtype=float)
    if backend() == "st":
        global _ST_MODEL
        if _ST_MODEL is None:
            try:
                from sentence_transformers import SentenceTransformer
            except ImportError as e:  # clear message instead of a stack trace
                raise RuntimeError("EMBEDDINGS=st needs: pip install -r requirements-ml.txt") from e
            _ST_MODEL = SentenceTransformer(os.getenv("ST_MODEL", "all-MiniLM-L6-v2"))
        return np.asarray(_ST_MODEL.encode(texts, normalize_embeddings=True))
    from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
    stops = list(ENGLISH_STOP_WORDS | (stop_words or set()))
    try:
        return TfidfVectorizer(stop_words=stops, ngram_range=(1, 2), sublinear_tf=True).fit_transform(texts).toarray()
    except ValueError:          # every word was a stop word: no vocabulary, so every vector is empty
        return np.zeros((len(texts), 1))
