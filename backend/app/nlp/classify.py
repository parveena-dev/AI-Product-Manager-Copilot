"""Feedback type detection: pain_point | feature_request | praise | neutral.

Rule-based on purpose: transparent, fast, no model download. The validation
module measures how well it does against hand labels.
"""
import re
from .text import sentiment, tokens, NEG, has_issue_stem

FEATURE_PATTERNS = [
    r"\bplease (add|let|provide|support|allow|make)\b", r"\b(would|'d) (love|like|be (great|nice|helpful))\b",
    r"\bit would be (great|nice|helpful)\b", r"\bi wish\b", r"\bcan you (add|send|support|make)\b",
    r"\bwe need (the )?(ability|a|an|to)\b", r"\badd (a|an|support|rest|dark)\b", r"\bany plans to\b",
    r"\bfeature request\b", r"\bwould love\b", r"\bwe need\b.*\b(api|export|integration|option|filter|access|more)\b",
    r"^add\b", r"\bwould be (amazing|awesome|cool|useful)\b", r"\bwish (there|they|you)\b",
]
FEATURE_RE = re.compile("|".join(FEATURE_PATTERNS), re.I)
ISSUE_WORDS = NEG | {"stuck", "wrong", "poor", "worst", "bad", "issue"}


def classify(text: str, rating: float | None = None) -> str:
    """rating (1-5 stars) is optional; when present it settles the mixed "love it but..." cases."""
    if FEATURE_RE.search(text):
        return "feature_request"
    toks = set(tokens(text))
    sent = sentiment(text)
    issue = bool(toks & ISSUE_WORDS) or any(has_issue_stem(t) for t in toks)
    if rating is not None:
        if rating <= 2:
            return "pain_point"                 # 1-2 stars: a complaint
        if rating >= 4 and sent != "negative":  # 4-5 stars: only strongly negative wording counts as pain
            return "praise" if sent == "positive" else "neutral"
    if sent == "negative" or (issue and sent != "positive"):
        return "pain_point"
    if sent == "positive":
        return "praise"
    return "neutral"
