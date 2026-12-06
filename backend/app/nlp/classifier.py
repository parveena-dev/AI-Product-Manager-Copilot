"""Chooses how feedback is typed: rules (default), a trained model, or an LLM.

    CLASSIFIER=rules | ml | llm
Falls back to rules (and says so) when the chosen mode is not available.
"""
from __future__ import annotations
import logging, os
import numpy as np
from .classify import classify
from . import ml_classifier, llm_classify

log = logging.getLogger("classifier")


def _clean(r):
    try:
        return None if r is None or np.isnan(float(r)) else float(r)
    except (TypeError, ValueError):
        return None


def classify_all(texts: list[str], ratings: list | None = None) -> tuple[list[str], str]:
    """Returns (labels, mode actually used)."""
    ratings = [_clean(r) for r in (ratings if ratings is not None else [None] * len(texts))]
    mode = os.getenv("CLASSIFIER", "rules").lower()
    if mode == "ml":
        model = ml_classifier.load()
        if model is not None:
            return ml_classifier.predict(model, texts, ratings), "ml"
        log.warning("CLASSIFIER=ml but no trained model found; run scripts/train_classifier.py. Using rules.")
    elif mode == "llm":
        try:
            return llm_classify.classify_batch(texts, ratings), "llm"
        except Exception as e:  # network, key, quota, bad output
            log.warning("LLM classifier unavailable (%s). Using rules.", e)
    return [classify(t, r) for t, r in zip(texts, ratings)], "rules"
