# Evaluation on `data/heldout_eval.csv` (34 labelled rows)

Class counts: pain_point=18, feature_request=8, praise=4, neutral=4

## Feedback-type classification

| Method | Accuracy | Macro F1 | Pain-point precision | Recall | F1 |
|---|---|---|---|---|---|
| Rules | 0.735 | 0.669 | 1.0 | 0.778 | 0.875 |
| Trained model (trained on realistic_eval.csv, 52 rows) | 0.882 | 0.749 | 0.947 | 1.0 | 0.973 |

Best macro F1: **Trained model (trained on realistic_eval.csv, 52 rows)**.

### Where the rules are wrong

| Feedback | Expected | Rules said |
|---|---|---|
| Scrolling is choppy and the whole thing stutters | pain_point | neutral |
| Good app but learning it took way too long | pain_point | praise |
| Text is too small and the layout feels cramped | pain_point | neutral |
| Tags and folders are a pain to manage | pain_point | neutral |
| Can we get a way to share notes with a link | feature_request | neutral |
| It would be so good to write with my pen on the tablet | feature_request | praise |
| Need a web clipper for saving articles | feature_request | neutral |
| Use it every day, couldn't live without it | praise | neutral |
| Fast and reliable, really happy with it | praise | neutral |

## Themes

Theme accuracy on pain points (rules + taxonomy): **0.389**


## Feature grouping (embeddings: `tfidf`)

| Distance threshold | Groups found | Adjusted Rand index |
|---|---|---|
| 0.3 | 8 | 0.000 |
| 0.45 | 8 | 0.000 |
| 0.6 | 8 | 0.000 |
| 0.75 | 7 | 0.364 |
| 0.9 | 6 | 0.632 |
| 0.95 | 6 | 0.632 |

True groups: 4. Best threshold here: **0.9** (ARI 0.632).


> Small label sets give noisy numbers. Re-run on your team's real labelled data before quoting these.
