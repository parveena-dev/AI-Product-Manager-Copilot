"""Accuracy validation against hand labels (label_type, label_theme, label_group).

Reports:
  - pain-point detection: precision / recall / F1 (pain_point vs everything else)
  - feedback-type accuracy (4 classes)
  - theme accuracy on labelled pain points
  - feature grouping: pairwise precision/recall + Adjusted Rand Index + homogeneity/completeness
"""
from __future__ import annotations
import pandas as pd
from sklearn.metrics import (adjusted_rand_score, homogeneity_score, completeness_score,
                             precision_recall_fscore_support, accuracy_score)


def validate_against_labels(df: pd.DataFrame) -> dict | None:
    if "label_type" not in df.columns:
        return None
    lab = df.dropna(subset=["label_type"])
    lab = lab[lab["label_type"].astype(str).str.len() > 0]
    if lab.empty:
        return None

    y_true = (lab["label_type"] == "pain_point").astype(int)
    y_pred = (lab["type"] == "pain_point").astype(int)
    p, r, f, _ = precision_recall_fscore_support(y_true, y_pred, average="binary", zero_division=0)
    result = {
        "labelled_rows": int(len(lab)),
        "pain_point_detection": {"precision": round(p, 3), "recall": round(r, 3), "f1": round(f, 3)},
        "type_accuracy": round(accuracy_score(lab["label_type"], lab["type"]), 3),
    }

    # misclassified examples help the team improve the rules
    wrong = lab[lab["label_type"] != lab["type"]].drop_duplicates("text").head(8)
    result["type_errors"] = [{"text": t, "expected": e, "got": g}
                             for t, e, g in zip(wrong["text"], wrong["label_type"], wrong["type"])]

    th = lab[(lab["label_type"] == "pain_point") & (lab.get("label_theme", "").astype(str).str.len() > 0)]
    if len(th):
        result["theme_accuracy"] = round(float((th["label_theme"] == th["theme"]).mean()), 3)
        bad = th[th["label_theme"] != th["theme"]].drop_duplicates("text").head(6)
        result["theme_errors"] = [{"text": t, "expected": e, "got": g}
                                  for t, e, g in zip(bad["text"], bad["label_theme"], bad["theme"])]

    fr = lab[(lab["label_type"] == "feature_request") & lab["label_group"].astype(str).str.len().gt(0)
             & lab["feature_cluster"].notna()]
    if len(fr) > 1:
        t, pr = fr["label_group"].tolist(), fr["feature_cluster"].astype(int).tolist()
        pairs_tp = pairs_pred = pairs_true = 0
        for i in range(len(t)):
            for j in range(i + 1, len(t)):
                same_t, same_p = t[i] == t[j], pr[i] == pr[j]
                pairs_tp += same_t and same_p
                pairs_pred += same_p
                pairs_true += same_t
        result["feature_grouping"] = {
            "pairwise_precision": round(pairs_tp / pairs_pred, 3) if pairs_pred else 0.0,
            "pairwise_recall": round(pairs_tp / pairs_true, 3) if pairs_true else 0.0,
            "adjusted_rand_index": round(adjusted_rand_score(t, pr), 3),
            "homogeneity": round(homogeneity_score(t, pr), 3),
            "completeness": round(completeness_score(t, pr), 3),
            "true_groups": len(set(t)), "found_groups": len(set(pr)),
        }
    return result
