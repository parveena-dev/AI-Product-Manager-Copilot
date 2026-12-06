"""Shared text helpers: normalization + a tiny rule-based sentiment scorer."""
import re

POS = {"love", "great", "good", "helpful", "excellent", "fantastic", "easy", "clean", "intuitive",
       "quick", "friendly", "enjoy", "amazing", "simple", "clear", "better", "nice", "save",
       "best", "smooth", "recommend", "perfect", "awesome", "works"}
NEG = {"slow", "confusing", "confused", "crash", "crashes", "bug", "error", "fails", "failed", "broke",
       "broken", "late", "terrible", "frustrating", "annoying", "unclear", "expensive", "steep",
       "unfair", "lags", "freezes", "unresponsive", "missing", "outdated", "painful", "lost", "useless",
       "unhelpful", "problem", "issue", "difficult", "hard", "stopped", "degraded", "forever", "duplicate",
       "cannot", "miss", "nobody", "ignored", "bad", "cluttered", "complicated", "tiny", "skips", "ruined",
       "spinning", "disappeared", "loops", "never", "twice"}
NEGATORS = {"not", "never", "no", "hardly"}
# stems so "slowly", "crashing", "confusion" are caught too
POS_STEMS = ("love", "great", "help", "excellen", "fantast", "intuiti", "friend", "enjoy", "amaz")
NEG_STEMS = ("slow", "crash", "confus", "frustrat", "annoy", "unclear", "expens", "freez", "unrespons",
             "outdat", "painful", "degrad", "fail", "broke", "terribl", "unhelp", "disappoint")


def has_issue_stem(tok: str) -> bool:
    return tok.startswith(NEG_STEMS)


def _hit(tok: str, words: set, stems: tuple) -> bool:
    return tok in words or tok.startswith(stems)


def tokens(text: str) -> list[str]:
    return re.findall(r"[a-z']+", text.lower())


def sentiment(text: str) -> str:
    toks = tokens(text)
    score = 0
    for i, t in enumerate(toks):
        s = 1 if _hit(t, POS, POS_STEMS) else -1 if _hit(t, NEG, NEG_STEMS) else 0
        if s and i > 0 and toks[i - 1] in NEGATORS:
            s = -s
        score += s
    return "positive" if score > 0 else "negative" if score < 0 else "neutral"
