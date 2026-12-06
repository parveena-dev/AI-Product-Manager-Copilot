"""Merge labelled parts from several people into one file, and report disagreements.

    python scripts/merge_labels.py data/labelled_part1.csv data/labelled_part2.csv ... --out data/labelled.csv

If the same text appears in more than one part with different label_type, it is listed so the
team can settle it (this also shows how consistent your labelling is).
"""
import argparse
import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("parts", nargs="+")
ap.add_argument("--out", required=True)
a = ap.parse_args()

df = pd.concat([pd.read_csv(p).assign(_part=p) for p in a.parts], ignore_index=True)
for c in ("label_type", "label_theme", "label_group"):
    df[c] = df[c].fillna("").astype(str).str.strip()

unlabelled = df[df["label_type"] == ""]
print(f"{len(df)} rows, {len(unlabelled)} still missing label_type")
bad = df[(df["label_type"] != "") & ~df["label_type"].isin(["pain_point", "feature_request", "praise", "neutral"])]
if len(bad):
    print("Invalid label_type values (fix these):")
    print(bad[["_part", "text", "label_type"]].to_string(index=False))

done = df[df["label_type"] != ""]
dup = done.groupby("text")["label_type"].nunique()
conflicts = dup[dup > 1].index
if len(conflicts):
    print(f"\n{len(conflicts)} texts have conflicting labels:")
    print(done[done["text"].isin(conflicts)].sort_values("text")[["text", "label_type", "_part"]].to_string(index=False))

merged = done.drop_duplicates("text").drop(columns="_part").reset_index(drop=True)
merged["id"] = range(1, len(merged) + 1)
merged.to_csv(a.out, index=False)
print(f"\nsaved {len(merged)} labelled rows to {a.out}")
