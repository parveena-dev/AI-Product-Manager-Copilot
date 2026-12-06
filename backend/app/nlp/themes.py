"""Theme extraction (architecture block 4: Theme Detection).

Hybrid approach:
  1. Seed taxonomy -> stable, PM-friendly theme names for known topics.
  2. Anything the taxonomy can't place goes through TF-IDF + KMeans so *new*
     topics are discovered and named from their top terms ("emerging: ...").
"""
from __future__ import annotations
import re
import numpy as np
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer
from . import embeddings

TAXONOMY: dict[str, list[str]] = {
    "Onboarding": ["onboarding", "setup", "set up", "getting started", "first workspace", "tutorial", "sign up", "signing up", "new users"],
    "Performance": ["slow", "slowly", "lag", "lags", "freez", "load time", "loads", "unresponsive", "performance", "forever"],
    "Notifications": ["notification", "alert", "push", "reminder", "digest"],
    "Reliability": ["crash", "bug", "error", "fails", "failed", "broke", "broken", "sync", "went missing", "reset"],
    "Login/Account": ["login", "log in", "sign in", "password", "account", "verification", "locked out"],
    "Pricing": ["price", "pricing", "expensive", "cost", "billing", "invoice", "plan", "seats"],
    "Support": ["support", "ticket", "help center", "replied", "reply", "customer service"],
    "Roadmap": ["roadmap", "timeline", "planning"],
    "UI/UX": ["interface", "layout", "design", "intuitive", "clean", "navigation"],
    "Insights": ["insight", "summary", "summaries", "dashboard shows", "themes"],
}
STOP_EXTRA = {"app", "apps", "just", "really", "would", "could", "also", "get", "got", "use", "using", "one", "like",
              "love", "great", "good", "nice", "best", "awesome", "amazing", "excellent", "perfect", "bad", "ok", "okay",
              "thanks", "thank", "much", "very", "better", "wow", "cool", "fine", "star", "stars", "time", "even",
              "make", "work", "works", "working", "need", "want", "yes", "review", "reviews", "app", "apps"}
MIN_CLUSTER = 5  # clusters smaller than this are not worth naming as a theme


def taxonomy_theme(text: str) -> str | None:
    low = text.lower()
    scores = {t: sum(1 for k in kws if re.search(r"\b" + re.escape(k), low)) for t, kws in TAXONOMY.items()}
    best, n = max(scores.items(), key=lambda kv: kv[1])
    return best if n else None


def _top_terms(vec: TfidfVectorizer, center: np.ndarray, n: int = 3) -> str:
    terms = np.array(vec.get_feature_names_out())
    return ", ".join(terms[np.argsort(center)[::-1][:n]])


def extract_themes(texts: list[str], max_emerging: int | None = None) -> list[str]:
    """Return one theme label per text."""
    labels = [taxonomy_theme(t) for t in texts]
    unplaced = [i for i, l in enumerate(labels) if l is None]
    if len(unplaced) >= 6:
        docs = [texts[i] for i in unplaced]
        from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
        vec = TfidfVectorizer(stop_words=list(ENGLISH_STOP_WORDS | STOP_EXTRA), ngram_range=(1, 2), min_df=1,
                              token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z]+\b")   # words only, no numbers
        try:
            X = vec.fit_transform(docs)
        except ValueError:          # every word was a stop word: nothing to cluster
            return [l or "Other" for l in labels]
        # small data: a few clusters; large data: more, so one giant lump does not swallow everything
        k = max_emerging or int(np.clip(len(docs) // 60, 3, 8))
        k = min(k, max(1, len(docs) // 4), len(set(docs)))   # never more clusters than distinct texts
        feats = X if embeddings.backend() == "tfidf" else embeddings.embed(docs)
        km = KMeans(n_clusters=k, n_init=10, random_state=0).fit(feats)
        # name each cluster from its members' TF-IDF terms (works for any backend)
        names = {c: f"Emerging: {_top_terms(vec, np.asarray(X[km.labels_ == c].mean(axis=0)).ravel())}" for c in set(km.labels_.tolist())}   # only clusters that really exist (duplicates can merge some)
        sizes = np.bincount(km.labels_, minlength=k)
        for idx, c in zip(unplaced, km.labels_):
            labels[idx] = names[int(c)] if sizes[c] >= MIN_CLUSTER else None
    return [l or "Other" for l in labels]
