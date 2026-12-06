"""Download real, dated Google Play reviews for one app (run on YOUR machine; needs internet).

    pip install google-play-scraper
    python data/fetch_play_reviews.py notion.id 1500                      # newest reviews, any star rating
    python data/fetch_play_reviews.py notion.id 1500 data/notion_mix.csv mixed   # complaint-heavy sample

Modes:
  natural (default)  newest reviews as they come - mostly 4-5 stars, so few complaints.
  mixed              pulls by star rating: 30% 1-star, 20% 2-star, 20% 3-star, 15% 4-star, 15% 5-star.
                     Use this for hand-labelling and validation (enough pain points to measure).

Find an app's id in its Play Store URL: play.google.com/store/apps/details?id=<APP_ID>
Output columns: text, date, source, rating
"""
import csv, sys
from google_play_scraper import Sort, reviews

app_id = sys.argv[1] if len(sys.argv) > 1 else "notion.id"
target = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
out = sys.argv[3] if len(sys.argv) > 3 else f"data/{app_id.split('.')[-1]}_reviews.csv"
mode = sys.argv[4] if len(sys.argv) > 4 else "natural"

WEIGHTS = {1: 0.30, 2: 0.20, 3: 0.20, 4: 0.15, 5: 0.15}


def fetch(n, star=None):
    got, token = [], None
    while len(got) < n:
        batch, token = reviews(app_id, lang="en", country="us", sort=Sort.NEWEST,
                               count=min(200, n - len(got)), filter_score_with=star,
                               continuation_token=token)
        got += batch
        print(f"  {'star ' + str(star) if star else 'all'}: {len(got)}/{n}")
        if token is None or not batch:
            break
    return got


if mode == "mixed":
    rows = []
    for star, w in WEIGHTS.items():
        rows += fetch(int(target * w), star)
else:
    rows = fetch(target)

seen, unique = set(), []
for r in rows:                      # a review can show up twice across pages
    if r["reviewId"] not in seen:
        seen.add(r["reviewId"])
        unique.append(r)

with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["text", "date", "source", "rating"])
    for r in unique:
        if r.get("content"):
            w.writerow([r["content"], r["at"].date().isoformat(), "google_play", r["score"]])
print(f"saved {len(unique)} reviews to {out}")
