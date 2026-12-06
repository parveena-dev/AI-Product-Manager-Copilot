"""Train the feedback-type classifier on a hand-labelled CSV and save it.

    python scripts/train_classifier.py data/labelled.csv
Then run the app with:   set CLASSIFIER=ml     (PowerShell: $env:CLASSIFIER="ml")

Needs columns: text, label_type (pain_point|feature_request|praise|neutral); rating is optional.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
from app.nlp import ml_classifier as ml

path = sys.argv[1] if len(sys.argv) > 1 else "data/realistic_eval.csv"
df = pd.read_csv(path).dropna(subset=["text", "label_type"])
df = df[df["label_type"].isin(ml.LABELS)]
ratings = df["rating"].tolist() if "rating" in df.columns else [None] * len(df)
print(f"Training on {len(df)} rows:", df["label_type"].value_counts().to_dict())
if len(df) < 100:
    print("WARNING: fewer than 100 labelled rows - the model will be weak. Label more before trusting it.")
model = ml.train(df["text"].tolist(), ratings, df["label_type"].tolist())
print("saved", ml.save(model))
