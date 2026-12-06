"""Generates data/sample_feedback.csv with hand-style labels for validation.

Labels:
  label_type  : pain_point | feature_request | praise | neutral
  label_theme : theme for pain points / praise ("" for feature requests)
  label_group : feature group id for feature requests ("" otherwise)

The data is synthetic (template-based, with noise) so Milestone 2 can be
demonstrated and measured. Replace it with real exports for the final demo.
"""
import csv, random
from datetime import date, timedelta

random.seed(7)
SOURCES = ["app_reviews", "support_tickets", "survey", "interviews", "feature_requests"]

PAIN = {
    "Onboarding": [
        "The onboarding process is confusing and takes too long.",
        "I could not find the project setup guide, getting started was painful.",
        "New users get lost when creating their first workspace, the setup steps are unclear.",
        "Signing up was easy but the onboarding tutorial is hard to follow.",
        "It took our team two days to get set up because the setup instructions are confusing.",
    ],
    "Performance": [
        "The dashboard loads slowly when I open a large workspace.",
        "The app is very slow and sometimes freezes when I import a big file.",
        "Page load times are terrible, searching feedback lags for several seconds.",
        "Reports take forever to generate and the app becomes unresponsive.",
        "Performance has degraded, everything feels slow lately.",
    ],
    "Notifications": [
        "Notifications sometimes arrive late, I miss important updates.",
        "I get duplicate notification emails for the same comment, it is annoying.",
        "The notification settings are confusing and I cannot turn off alerts.",
        "Alerts arrive hours after the event so they are useless.",
        "Push notifications stopped working after the last update.",
    ],
    "Reliability": [
        "The app crashes whenever I upload a CSV with more than 5000 rows.",
        "I keep getting an error message when saving my work, it fails randomly.",
        "There is a bug where filters reset after refreshing the page.",
        "Exports fail with a server error about once a day.",
        "The sync broke again and my data went missing for an hour.",
    ],
    "Pricing": [
        "The pricing is too expensive for small teams.",
        "The jump from the starter plan to the pro plan is too steep and unfair.",
        "We cannot justify the cost, billing for extra seats is confusing.",
        "Invoices are unclear and the price keeps increasing.",
    ],
    "Support": [
        "Support took three days to answer my ticket, very frustrating.",
        "The help center articles are outdated and did not solve my problem.",
        "Nobody replied to my support request and I had to ask twice.",
        "Customer support was unhelpful and just sent generic links.",
    ],
}

PRAISE = {
    "Roadmap": ["I love the new roadmap view, it is clear and helpful for planning.",
                "The roadmap timeline is great, planning with it is so much easier."],
    "UI/UX": ["The interface is clean and easy to use, great design.",
              "Really enjoy the new layout, everything is simple and intuitive."],
    "Insights": ["The theme summaries are excellent and save us hours every week.",
                 "Love how the insights dashboard shows what customers care about."],
    "Support": ["Support was quick and very helpful, solved my issue in minutes.",
                "The support team is fantastic and friendly."],
}

NEUTRAL = ["I use the app mostly on weekdays with my product team.",
           "We imported feedback from three different sources last month.",
           "Our team has five product managers using the workspace."]

FEATURES = {
    "F1-export-pdf": ["Please add export to PDF for reports.",
                      "It would be great to download the dashboard as a PDF.",
                      "Can you add a PDF export option for the insights report?",
                      "We need the ability to export summaries as PDF files."],
    "F2-segment-filter": ["Please let us filter feedback by customer segment.",
                          "I wish I could filter feedback by user segment or plan.",
                          "It would be helpful to segment feedback by customer type.",
                          "Add a filter for customer segment on the feedback page."],
    "F3-jira-integration": ["Please add a Jira integration to push stories directly.",
                            "Would love an integration with Jira for creating tickets.",
                            "Can you add Jira sync so insights become tickets automatically?"],
    "F4-dark-mode": ["Please add a dark mode, the white screen hurts at night.",
                     "It would be nice to have a dark theme option.",
                     "Add dark mode support, my eyes would thank you."],
    "F5-slack-alerts": ["Please add Slack alerts when a new pain point trends upward.",
                        "Would love Slack integration to get weekly theme digests.",
                        "Can you send theme summaries to a Slack channel?"],
    "F6-api-access": ["Please provide a public API so we can pull insights into our BI tool.",
                      "We need API access to export raw feedback programmatically.",
                      "Add REST API endpoints for the themes data."],
}

# weekly weights (12 weeks): some themes rise, some fall -> gives trend analysis something to find
def weight(theme, w):
    if theme == "Performance": return 1 + w * 0.5      # rising
    if theme == "Onboarding": return 5 - w * 0.35       # falling
    if theme == "Notifications": return 2 + (w % 3) * 0.2
    if theme == "Reliability": return 2 + (1.5 if w > 8 else 0)
    return 1.5

rows, start = [], date(2026, 8, 31)
for w in range(12):
    wk = start + timedelta(weeks=w)
    for theme, texts in PAIN.items():
        n = max(0, round(weight(theme, w) * random.uniform(0.6, 1.1)))
        for _ in range(n):
            rows.append((wk + timedelta(days=random.randint(0, 6)), random.choice(SOURCES[:4]),
                         random.choice(texts), "pain_point", theme, ""))
    for theme, texts in PRAISE.items():
        if random.random() < 0.45:
            rows.append((wk + timedelta(days=random.randint(0, 6)), random.choice(SOURCES[:4]),
                         random.choice(texts), "praise", theme, ""))
    for g, texts in FEATURES.items():
        if random.random() < 0.55:
            rows.append((wk + timedelta(days=random.randint(0, 6)), "feature_requests",
                         random.choice(texts), "feature_request", "", g))
    if random.random() < 0.6:
        rows.append((wk + timedelta(days=random.randint(0, 6)), random.choice(SOURCES[:4]),
                     random.choice(NEUTRAL), "neutral", "", ""))

random.shuffle(rows)
rows.sort(key=lambda r: r[0])
with open("data/sample_feedback.csv", "w", newline="", encoding="utf-8") as f:
    wr = csv.writer(f)
    wr.writerow(["id", "date", "source", "text", "label_type", "label_theme", "label_group"])
    for i, r in enumerate(rows, 1):
        wr.writerow([i, r[0].isoformat(), r[1], r[2], r[3], r[4], r[5]])
print(len(rows), "rows written")
