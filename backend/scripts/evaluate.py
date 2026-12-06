"""Compare classifiers and clustering settings on a hand-labelled CSV. Writes reports/evaluation.md.

    python scripts/evaluate.py data/realistic_eval.csv
    python scripts/evaluate.py data/labelled.csv          # your team's real labels

Compares: rules  |  trained model (cross-validated: each row predicted by a model that never saw it)
          |  LLM (only if ANTHROPIC_API_KEY is set)
Also sweeps the feature-clustering distance threshold using the *true* labels as input, so the
clustering is measured on its own.
"""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
from sklearn.metrics import adjusted_rand_score
from app.ingestion import ingest
from app.nlp import ml_classifier as ml, embeddings
from app.nlp.classify import classify
from app.nlp.features import cluster_requests
from app.pipeline import analyze

args = [a for a in sys.argv[1:] if not a.startswith("--")]
path = args[0] if args else "data/realistic_eval.csv"
train_path = sys.argv[sys.argv.index("--train") + 1] if "--train" in sys.argv else None
if train_path and train_path in args:
    args.remove(train_path)
    path = args[0]
raw = pd.read_csv(path)
for c in ("label_type", "label_theme", "label_group"):
    raw[c] = raw[c].fillna("").astype(str).str.strip() if c in raw.columns else ""
raw = raw[raw["label_type"] != ""].reset_index(drop=True)
texts = raw["text"].tolist()
ratings = pd.to_numeric(raw["rating"], errors="coerce").tolist() if "rating" in raw.columns else [None] * len(raw)
truth = raw["label_type"].tolist()
lines = [f"# Evaluation on `{path}` ({len(raw)} labelled rows)\n",
         "Class counts: " + ", ".join(f"{k}={v}" for k, v in raw["label_type"].value_counts().items()) + "\n"]

results = {}
rules_pred = [classify(t, None if pd.isna(r) else r) for t, r in zip(texts, ratings)]
results["Rules"] = (ml.metrics(truth, rules_pred), rules_pred)
try:
    if train_path:  # train on one file, test on another: the fairest comparison
        tr = pd.read_csv(train_path).dropna(subset=["text", "label_type"])
        model = ml.train(tr["text"].tolist(), tr["rating"].tolist() if "rating" in tr else None, tr["label_type"].tolist())
        ml_pred = ml.predict(model, texts, ratings)
        results[f"Trained model (trained on {Path(train_path).name}, {len(tr)} rows)"] = (ml.metrics(truth, ml_pred), ml_pred)
    else:
        ml_pred = ml.cross_val_predict(texts, ratings, truth)
        results["Trained model (cross-validated)"] = (ml.metrics(truth, ml_pred), ml_pred)
except ValueError as e:
    lines.append(f"Trained model skipped: {e}\n")
if os.getenv("ANTHROPIC_API_KEY"):
    from app.nlp import llm_classify
    try:
        llm_pred = llm_classify.classify_batch(texts, [None if pd.isna(r) else r for r in ratings])
        results["LLM"] = (ml.metrics(truth, llm_pred), llm_pred)
    except Exception as e:
        lines.append(f"LLM skipped: {e}\n")

lines += ["## Feedback-type classification\n", "| Method | Accuracy | Macro F1 | Pain-point precision | Recall | F1 |", "|---|---|---|---|---|---|"]
for name, (m, _) in results.items():
    lines.append(f"| {name} | {m['accuracy']} | {m['macro_f1']} | {m['pain_precision']} | {m['pain_recall']} | {m['pain_f1']} |")

best = max(results, key=lambda k: results[k][0]["macro_f1"])
lines.append(f"\nBest macro F1: **{best}**.\n")
errs = [(t, a, b) for t, a, b in zip(texts, truth, results["Rules"][1]) if a != b]
err_title = "### Where the rules are wrong\n"
if errs:
    lines += ["### Where the rules are wrong\n", "| Feedback | Expected | Rules said |", "|---|---|---|"]
    lines += [f"| {t} | {a} | {b} |" for t, a, b in errs[:15]]

# theme accuracy through the real pipeline (rules mode)
res = analyze(ingest("eval.csv", raw.to_csv(index=False).encode()))["validation"]
if res and "theme_accuracy" in res:
    lines.append(f"\n## Themes\n\nTheme accuracy on pain points (rules + taxonomy): **{res['theme_accuracy']}**\n")

# clustering sweep on gold feature requests
fr = raw[(raw["label_type"] == "feature_request") & (raw["label_group"] != "")].copy()
if len(fr) > 2:
    fr["type"] = "feature_request"
    fr["date"] = pd.Timestamp("2026-01-01")
    fr["source"] = "x"
    fr["id"] = range(len(fr))
    lines += [f"\n## Feature grouping (embeddings: `{embeddings.backend()}`)\n", "| Distance threshold | Groups found | Adjusted Rand index |", "|---|---|---|"]
    best_t, best_ari = None, -1
    for th in (0.3, 0.45, 0.6, 0.75, 0.9, 0.95):
        ids, _ = cluster_requests(fr, distance_threshold=th)
        ari = adjusted_rand_score(fr["label_group"], ids.loc[fr.index])
        lines.append(f"| {th} | {ids.nunique()} | {ari:.3f} |")
        if ari > best_ari:
            best_t, best_ari = th, ari
    lines.append(f"\nTrue groups: {fr['label_group'].nunique()}. Best threshold here: **{best_t}** (ARI {best_ari:.3f}).\n")

lines.append(f"\n> Small label sets give noisy numbers. Re-run on your team's real labelled data before quoting these.\n")
out = Path(__file__).resolve().parents[1] / "reports" / "evaluation.md"
out.parent.mkdir(exist_ok=True)
out.write_text("\n".join(lines), encoding="utf-8")
print("\n".join(lines))
print(f"\nsaved {out}")
