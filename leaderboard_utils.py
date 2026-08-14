# leaderboard_utils.py
# Shared leaderboard helpers used by evaluate.py and generate_leaderboard_html.py.

import os
import sys

import pandas as pd

LEADERBOARD_FILE = "final_leaderboard.csv"
TEAM_COLUMN = "Team"
ACCURACY_COLUMN = "Accuracy"
F1_COLUMN = "F1-Score"
LEADERBOARD_COLUMNS = [TEAM_COLUMN, ACCURACY_COLUMN, F1_COLUMN]

# Historical spellings of the F1 column found in older leaderboard files.
F1_COLUMN_ALIASES = ["F1", "F1-score", "F1_Score", "f1-score"]


def fail(message):
    print(message)
    sys.exit(1)


def normalize_columns(df):
    """Rename legacy metric column spellings to the canonical ones."""
    aliases = {alias: F1_COLUMN for alias in F1_COLUMN_ALIASES if alias in df.columns}
    return df.rename(columns=aliases) if aliases else df


def load_leaderboard(path=LEADERBOARD_FILE):
    """Read the leaderboard, or return an empty one when it does not exist yet."""
    if not os.path.exists(path):
        return pd.DataFrame(columns=LEADERBOARD_COLUMNS)
    return normalize_columns(pd.read_csv(path))


def sort_by_metric(df, metric):
    if metric not in df.columns:
        fail(f"Error: Metric '{metric}' not found in leaderboard columns: {list(df.columns)}")
    return df.sort_values(by=metric, ascending=False)


def metric_stats(series):
    """Summary statistics for a single metric column."""
    return {
        "max": series.max(),
        "min": series.min(),
        "mean": series.mean(),
        "median": series.median(),
        "std": series.std(),
    }


def save_leaderboard(df, path=LEADERBOARD_FILE):
    df.to_csv(path, index=False)
