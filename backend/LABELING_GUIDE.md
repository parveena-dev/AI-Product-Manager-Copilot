# Labelling guide (read before labelling)

Everyone labels the same way, or the accuracy numbers mean nothing. Do not look at what the app predicted.

## label_type (required, one of four)
| Label | Use when | Example |
|---|---|---|
| `pain_point` | The user reports a problem or frustration, even if they also praise something | "Love it but sync is so slow" |
| `feature_request` | The user asks for something new or different | "Please add dark mode" |
| `praise` | Positive, with no problem and no request | "Best note app I have used" |
| `neutral` | Facts, questions, or no opinion | "Using it for work since last year" |

Tie-breaks: a review that complains AND asks for a feature is `pain_point` if the complaint is the main point, otherwise `feature_request`. When truly unsure, choose `neutral` and move on.

## label_theme (only for pain_point rows)
Use one of: `Performance`, `Reliability`, `Login/Account`, `Pricing`, `Notifications`, `Support`, `Onboarding`, `UI/UX`, `Other`.
Pick the main cause. "App crashes" is Reliability; "app is slow" is Performance.

## label_group (only for feature_request rows)
Give requests that mean the same thing the same tag: `F1`, `F2`, ... Keep a shared list so two people do not give different tags to the same request. "Export as PDF" and "download as PDF" are the same group.

## Rules
- One row, one label. Leave label_theme / label_group empty where they do not apply.
- Do not edit the `text` column.
- 20 rows each, then send your file to the person running `scripts/merge_labels.py`.
