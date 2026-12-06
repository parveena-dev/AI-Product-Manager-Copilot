"""Sample rows from a prepared CSV and add empty label columns to fill in by hand (Excel/VS Code).

    python data/make_label_template.py data/notion_mix.csv data/labelled.csv 100
    python data/make_label_template.py data/notion_mix.csv data/labelled.csv 100 5   # split into 5 files of 20 rows

Fill label_type with: pain_point | feature_request | praise | neutral
Fill label_theme (pain points only) with a theme name, e.g. Performance, Onboarding, Pricing...
Fill label_group (feature requests only) with any shared tag, e.g. F1, F2 for similar requests.
Read LABELING_GUIDE.md first so everyone labels the same way.
Then merge: python scripts/merge_labels.py data/labelled_part*.csv --out data/labelled.csv
"""
import sys
import pandas as pd

src, dst = sys.argv[1], sys.argv[2]
n = int(sys.argv[3]) if len(sys.argv) > 3 else 100
parts = int(sys.argv[4]) if len(sys.argv) > 4 else 1
df = pd.read_csv(src)
df = df.sample(min(n, len(df)), random_state=1).sort_values("date" if "date" in df.columns else "text")
df.insert(0, "id", range(1, len(df) + 1))
for c in ("label_type", "label_theme", "label_group"):
    df[c] = ""
if parts <= 1:
    df.to_csv(dst, index=False)
    print(f"saved {len(df)} rows to {dst} - now label them by hand")
else:
    base = dst.rsplit(".", 1)[0]
    df = df.sample(frac=1, random_state=2)  # shuffle so each person gets a mix of dates
    for i in range(parts):
        chunk = df.iloc[i::parts]
        chunk.to_csv(f"{base}_part{i + 1}.csv", index=False)
        print(f"saved {len(chunk)} rows to {base}_part{i + 1}.csv")
