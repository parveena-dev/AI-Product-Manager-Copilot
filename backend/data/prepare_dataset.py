"""Turn any downloaded review CSV (Kaggle, Hugging Face, Zenodo...) into the format the app reads.

    python data/prepare_dataset.py raw.csv --text-cols pros cons --date-col submittedAt --out data/g2.csv
    python data/prepare_dataset.py raw.csv --text-cols content --date-col at --out data/reviews.csv

Several --text-cols are joined into one row of text. Missing dates are fine (trends need dates, though).
"""
import argparse
import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("input")
ap.add_argument("--text-cols", nargs="+", required=True)
ap.add_argument("--date-col")
ap.add_argument("--source", default="reviews")
ap.add_argument("--max-rows", type=int, default=2000)
ap.add_argument("--out", required=True)
a = ap.parse_args()

df = pd.read_csv(a.input, low_memory=False)
missing = [c for c in a.text_cols if c not in df.columns]
if missing:
    raise SystemExit(f"Columns not found: {missing}. Available: {list(df.columns)}")

out = pd.DataFrame({"text": df[a.text_cols].fillna("").astype(str).agg(" ".join, axis=1).str.strip()})
if a.date_col:
    out["date"] = pd.to_datetime(df[a.date_col], errors="coerce", utc=True).dt.date
out["source"] = a.source
out = out[out["text"].str.len() >= 8].head(a.max_rows)
out.to_csv(a.out, index=False)
print(f"saved {len(out)} rows to {a.out}")
