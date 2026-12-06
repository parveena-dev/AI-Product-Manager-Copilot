"""Optional LLM classifier (Claude). Off by default.

    set ANTHROPIC_API_KEY=sk-ant-...     (never commit this)
    set CLASSIFIER=llm
    set LLM_MODEL=claude-haiku-5-5       (optional; cheap and fast)

Reviews are sent in batches; any answer that is not a valid label falls back to the rules.
Review text is sent to Anthropic's API, so only use it with data you are allowed to share.
"""
from __future__ import annotations
import json, os, re
import httpx
from .classify import classify

API_URL = "https://api.anthropic.com/v1/messages"
VALID = {"pain_point", "feature_request", "praise", "neutral"}
BATCH = 25
SYSTEM = """You label customer feedback about a software product. For each numbered item answer with exactly one label:
- pain_point: reports a problem, complaint, bug, frustration or dissatisfaction (even if mixed with some praise)
- feature_request: asks for a new feature or change ("please add", "I wish", "would love")
- praise: positive feedback with no problem or request
- neutral: anything else (usage statements, questions, no opinion)
Star rating is context only. Reply with ONLY a JSON array of labels, in the same order, nothing else."""


class LLMError(RuntimeError):
    pass


def _call(client: httpx.Client, items: list[dict], key: str, model: str) -> list[str]:
    resp = client.post(API_URL, headers={"x-api-key": key, "anthropic-version": "2023-06-01",
                                         "content-type": "application/json"},
                       json={"model": model, "max_tokens": 1000, "system": SYSTEM,
                             "messages": [{"role": "user", "content": json.dumps(items)}]}, timeout=60)
    if resp.status_code != 200:
        raise LLMError(f"Anthropic API returned {resp.status_code}")
    text = "".join(b.get("text", "") for b in resp.json().get("content", []) if b.get("type") == "text")
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    try:
        labels = json.loads(text)
    except json.JSONDecodeError as e:
        raise LLMError("LLM did not return valid JSON") from e
    if not isinstance(labels, list) or len(labels) != len(items):
        raise LLMError("LLM returned the wrong number of labels")
    return [str(l) for l in labels]


def classify_batch(texts: list[str], ratings: list | None = None, client: httpx.Client | None = None) -> list[str]:
    key = os.getenv("ANTHROPIC_API_KEY")
    if not key:
        raise LLMError("ANTHROPIC_API_KEY is not set")
    model = os.getenv("LLM_MODEL", "claude-haiku-5-5")
    ratings = ratings if ratings is not None else [None] * len(texts)
    own = client is None
    client = client or httpx.Client()
    out: list[str] = []
    try:
        for i in range(0, len(texts), BATCH):
            chunk = [{"n": j + 1, "text": t[:600], "rating": None if r is None else float(r)}
                     for j, (t, r) in enumerate(zip(texts[i:i + BATCH], ratings[i:i + BATCH]))]
            labels = _call(client, chunk, key, model)
            for lab, t, r in zip(labels, texts[i:i + BATCH], ratings[i:i + BATCH]):
                out.append(lab if lab in VALID else classify(t, r))   # bad label -> rules
    finally:
        if own:
            client.close()
    return out
