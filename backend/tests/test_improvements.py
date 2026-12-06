import json, subprocess, sys
from pathlib import Path
import httpx
import numpy as np
import pandas as pd
import pytest
from app.nlp import embeddings, llm_classify, ml_classifier as ml
from app.nlp.classifier import classify_all
from app.nlp.features import cluster_requests
from app.pipeline import analyze
from app.ingestion import ingest

DATA = Path(__file__).resolve().parent.parent / "data"
ROOT = DATA.parent
REAL = pd.read_csv(DATA / "realistic_eval.csv")
HELD = pd.read_csv(DATA / "heldout_eval.csv")


def _trained():
    return ml.train(REAL["text"].tolist(), REAL["rating"].tolist(), REAL["label_type"].tolist())


# ---------- trained classifier ----------
def test_ml_beats_chance_on_unseen_text():
    m = _trained()
    pred = ml.predict(m, HELD["text"].tolist(), HELD["rating"].tolist())
    assert ml.metrics(HELD["label_type"].tolist(), pred)["accuracy"] >= 0.75


def test_ml_cross_val_needs_enough_examples():
    with pytest.raises(ValueError):
        ml.cross_val_predict(["a b c", "d e f", "g h i"], [None] * 3, ["pain_point", "praise", "neutral"])


def test_ml_save_and_load(tmp_path):
    m = _trained()
    path = ml.save(m, tmp_path / "m.joblib")
    assert ml.load(path).predict(["it crashes every time"])[0] in ml.LABELS
    assert ml.load(tmp_path / "missing.joblib") is None


# ---------- classifier switch ----------
def test_default_mode_is_rules(monkeypatch):
    monkeypatch.delenv("CLASSIFIER", raising=False)
    labels, mode = classify_all(["The app is very slow and crashes"], [1])
    assert mode == "rules" and labels == ["pain_point"]


def test_ml_mode_uses_model_or_falls_back(monkeypatch):
    monkeypatch.setenv("CLASSIFIER", "ml")
    monkeypatch.setattr(ml, "load", lambda: None)
    assert classify_all(["so slow"], [1])[1] == "rules"           # no model -> fallback
    model = _trained()
    monkeypatch.setattr(ml, "load", lambda: model)
    assert classify_all(["so slow"], [1])[1] == "ml"


def test_pipeline_reports_which_classifier_ran(monkeypatch):
    monkeypatch.delenv("CLASSIFIER", raising=False)
    out = analyze(ingest("s.csv", (DATA / "sample_feedback.csv").read_bytes()))
    assert out["summary"]["classifier"] == "rules" and out["summary"]["embeddings"] == "tfidf"


# ---------- LLM classifier (mocked, no network) ----------
def _mock_client(reply_text, status=200):
    def handler(request):
        body = json.loads(request.content)
        assert body["messages"][0]["role"] == "user"
        return httpx.Response(status, json={"content": [{"type": "text", "text": reply_text}]})
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_llm_parses_labels_and_repairs_bad_ones(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    texts = ["App crashes all the time", "Please add dark mode", "garbage label row"]
    reply = '```json\n["pain_point", "feature_request", "banana"]\n```'
    out = llm_classify.classify_batch(texts, [1, 4, 3], client=_mock_client(reply))
    assert out[:2] == ["pain_point", "feature_request"]
    assert out[2] in llm_classify.VALID                      # invalid label replaced by rules


def test_llm_errors_fall_back_to_rules(monkeypatch):
    monkeypatch.setenv("CLASSIFIER", "llm")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    labels, mode = classify_all(["Crashes constantly, terrible"], [1])
    assert mode == "rules" and labels == ["pain_point"]
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    with pytest.raises(llm_classify.LLMError):
        llm_classify.classify_batch(["x y z"], [3], client=_mock_client("not json"))
    with pytest.raises(llm_classify.LLMError):
        llm_classify.classify_batch(["x y z"], [3], client=_mock_client("[]", status=200))


# ---------- embeddings switch ----------
def test_custom_embedder_drives_clustering():
    # fake "semantic" embedder: texts that mention pdf/export are close, texts about dark are close
    def fake(texts):
        out = []
        for t in texts:
            t = t.lower()
            out.append([1.0, 0.0] if ("pdf" in t or "export" in t) else [0.0, 1.0])
        return np.array(out)
    embeddings.set_embedder(fake)
    try:
        assert embeddings.backend() == "custom" and embeddings.default_threshold() == 0.45
        df = pd.DataFrame({"type": "feature_request", "id": range(4), "source": "x", "date": pd.Timestamp("2026-01-01"),
                           "text": ["Please add PDF export", "Download as a PDF file please", "Add dark mode", "Would love a dark theme"]})
        ids, clusters = cluster_requests(df)
        assert ids.nunique() == 2 and ids.iloc[0] == ids.iloc[1] and ids.iloc[2] == ids.iloc[3]
    finally:
        embeddings.set_embedder(None)


def test_st_backend_gives_clear_error_when_not_installed(monkeypatch):
    monkeypatch.setenv("EMBEDDINGS", "st")
    try:
        import sentence_transformers  # noqa: F401
        pytest.skip("sentence-transformers is installed")
    except ImportError:
        with pytest.raises(RuntimeError, match="requirements-ml"):
            embeddings.embed(["hello world"])


# ---------- scripts ----------
def test_merge_labels_reports_conflicts(tmp_path):
    a = pd.DataFrame({"id": [1, 2], "text": ["it crashes", "love it"], "label_type": ["pain_point", "praise"], "label_theme": ["Reliability", ""], "label_group": ["", ""]})
    b = pd.DataFrame({"id": [1, 2], "text": ["it crashes", "add dark mode"], "label_type": ["neutral", "feature_request"], "label_theme": ["", ""], "label_group": ["", "F1"]})
    a.to_csv(tmp_path / "a.csv", index=False); b.to_csv(tmp_path / "b.csv", index=False)
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "merge_labels.py"), str(tmp_path / "a.csv"), str(tmp_path / "b.csv"),
                        "--out", str(tmp_path / "m.csv")], capture_output=True, text=True)
    assert r.returncode == 0 and "conflicting labels" in r.stdout
    assert len(pd.read_csv(tmp_path / "m.csv")) == 3


def test_label_template_can_split_into_parts(tmp_path):
    src = tmp_path / "in.csv"
    pd.DataFrame({"text": [f"review number {i} about the app" for i in range(50)], "date": "2026-10-01"}).to_csv(src, index=False)
    r = subprocess.run([sys.executable, str(DATA / "make_label_template.py"), str(src), str(tmp_path / "lab.csv"), "50", "5"],
                       capture_output=True, text=True)
    assert r.returncode == 0
    assert sorted(p.name for p in tmp_path.glob("lab_part*.csv")) == [f"lab_part{i}.csv" for i in range(1, 6)]
    assert all(len(pd.read_csv(p)) == 10 for p in tmp_path.glob("lab_part*.csv"))


# ---------- robustness on messy real-world text ----------
def test_requests_with_no_usable_words_do_not_crash():
    df = pd.DataFrame({"type": "feature_request", "id": range(6), "source": "x", "date": pd.Timestamp("2026-01-01"),
                       "text": ["Please add", "Would be amazing", "Add", "Please add PDF export", "Download as a PDF file please", "Add dark mode"]})
    ids, clusters = cluster_requests(df)
    assert len(ids) == 6
    assert any(c["title"].startswith("General requests") for c in clusters)
    assert sum(c["requests"] for c in clusters) == 6


def test_all_requests_empty_still_works():
    df = pd.DataFrame({"type": "feature_request", "id": range(3), "source": "x", "date": pd.Timestamp("2026-01-01"),
                       "text": ["Please add", "Add", "I wish"]})
    ids, clusters = cluster_requests(df)
    assert len(clusters) == 1 and clusters[0]["requests"] == 3


def test_pipeline_survives_messy_reviews():
    import random
    random.seed(5)
    base = ["Great app", "Good", "Love it", "ok", "Not working", "Crashes a lot", "Too slow", "Please add", "Add", "Would be amazing",
            "I wish", "Worst app ever", "Cant login", "Please add dark mode", "Add widget", "muy bueno", "Why is it so bad now"]
    rows = [(random.choice(base) + " " * (i % 3), random.choice([1, 2, 3, 4, 5, None]),
             pd.Timestamp("2026-06-14") + pd.Timedelta(days=random.randint(0, 160)), "google_play") for i in range(600)]
    csv = pd.DataFrame(rows, columns=["text", "rating", "date", "source"]).to_csv(index=False).encode()
    out = analyze(ingest("messy.csv", csv))
    assert out["summary"]["total"] > 0


def test_api_returns_readable_error_on_unexpected_failure(monkeypatch):
    from fastapi.testclient import TestClient
    import app.main as main
    monkeypatch.setattr(main, "analyze", lambda df: (_ for _ in ()).throw(RuntimeError("boom")))
    r = TestClient(main.app).post("/api/demo")
    assert r.status_code == 500 and "RuntimeError: boom" in r.json()["detail"]


# ---------- trends on long date ranges, theme clusters on big data ----------
def test_long_date_range_uses_months():
    from app.nlp.trends import weekly_counts, classify_trends
    dates = pd.date_range("2015-01-01", "2020-10-28", freq="3D")
    df = pd.DataFrame({"date": dates, "theme": ["Performance"] * len(dates)})
    w = weekly_counts(df, ["Performance"])
    assert w["unit"] == "month" and len(w["weeks"]) > 60
    assert classify_trends(w)[0]["theme"] == "Performance"


def test_short_date_range_stays_weekly():
    from app.nlp.trends import weekly_counts
    df = pd.DataFrame({"date": pd.date_range("2026-09-01", "2026-11-20", freq="2D"), "theme": "Pricing"})
    assert weekly_counts(df, ["Pricing"])["unit"] == "week"


def test_big_unplaced_set_gets_more_than_three_clusters():
    from app.nlp.themes import extract_themes
    words = ["alpha", "bravo", "charlie", "delta", "echo", "foxtrot", "golf", "hotel"]
    texts = [f"{words[i % 8]} {words[i % 8]}word thing {i % 8}" for i in range(600)]
    out = extract_themes(texts)
    assert len({t for t in out if t.startswith("Emerging")}) > 3


def test_many_duplicate_texts_do_not_crash_theme_naming():
    from app.nlp.themes import extract_themes
    texts = ["zzz confusing stuff"] * 300 + ["qqq hard to find things"] * 300 + ["yyy worst thing"] * 10
    out = extract_themes(texts)
    assert len(out) == len(texts)
