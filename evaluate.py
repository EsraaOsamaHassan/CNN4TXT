import pandas as pd
import sys
from sklearn.metrics import accuracy_score, f1_score
import os

from leaderboard_utils import (
    ACCURACY_COLUMN,
    F1_COLUMN,
    TEAM_COLUMN,
    fail,
    load_leaderboard,
    save_leaderboard,
    sort_by_metric,
)

# =========================
# CONFIGURATION
# =========================
# Choose ranking metric: ACCURACY_COLUMN or F1_COLUMN
metric = F1_COLUMN

# =========================
# Arguments
# =========================
if len(sys.argv) < 3:
    fail("Usage: python evaluate.py <submission_csv> <labels_csv>")

submission_csv = sys.argv[1]
labels_csv = sys.argv[2]

# =========================
# Get team name (GitHub username)
# =========================
github_user = os.environ.get("GITHUB_ACTOR")

if github_user is None:
    fail("Error: GITHUB_ACTOR not found.")

team_name = github_user

# =========================
# Load CSVs
# =========================
submission = pd.read_csv(submission_csv)
labels = pd.read_csv(labels_csv)

# =========================
# Merge and evaluate
# =========================
labels = labels.rename(columns={"label": "true_label"})
submission = submission.rename(columns={"label": "pred_label"})

merged = pd.merge(labels, submission, on="id")

y_true = merged["true_label"]
y_pred = merged["pred_label"]

accuracy = round(accuracy_score(y_true, y_pred) * 100, 2)
f1 = round(f1_score(y_true, y_pred, average="macro") * 100, 2)

print(f"Accuracy for {team_name}: {accuracy:.2f}%")
print(f"F1 Score for {team_name}: {f1:.2f}%")

new_entry = {
    TEAM_COLUMN: team_name,
    ACCURACY_COLUMN: accuracy,
    F1_COLUMN: f1
}

# =========================
# Load or create leaderboard
# =========================
leaderboard = load_leaderboard()

# 🔒 STRICT: only one submission allowed
if team_name in leaderboard[TEAM_COLUMN].values:
    fail(f"User '{team_name}' already submitted. Only first submission allowed.")

# =========================
# Add entry
# =========================
leaderboard = pd.concat([leaderboard, pd.DataFrame([new_entry])], ignore_index=True)

# =========================
# Sort by selected metric and save
# =========================
leaderboard = sort_by_metric(leaderboard, metric)

save_leaderboard(leaderboard)

print(f"\n🏆 Leaderboard sorted by {metric}")
print(leaderboard.to_string(index=False))
