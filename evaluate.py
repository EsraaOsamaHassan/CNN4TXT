import pandas as pd
import sys
from sklearn.metrics import accuracy_score, f1_score
import os

# =========================
# CONFIGURATION
# =========================
# Choose ranking metric: "Accuracy" or "F1-Score"
# metric = "Accuracy"   # change to "F1-Score" if needed
metric = "F1-Score"

leaderboard_file = "final_leaderboard.csv"


def fail(message):
    print(f"Error: {message}", file=sys.stderr)
    sys.exit(1)


def read_csv(path, description):
    if not os.path.isfile(path):
        fail(f"{description} not found: {path}")
    try:
        frame = pd.read_csv(path)
    except Exception as exc:
        fail(f"could not read {description} '{path}': {exc}")
    if frame.empty:
        fail(f"{description} '{path}' contains no rows")
    return frame


def require_columns(frame, columns, description):
    missing = [column for column in columns if column not in frame.columns]
    if missing:
        fail(
            f"{description} is missing required column(s) {missing}. "
            f"Found: {list(frame.columns)}"
        )


def main():
    # =========================
    # Arguments
    # =========================
    if len(sys.argv) < 3:
        print("Usage: python evaluate.py <submission_csv> <labels_csv>")
        sys.exit(1)

    submission_csv = sys.argv[1]
    labels_csv = sys.argv[2]

    # =========================
    # Get team name (GitHub username)
    # =========================
    team_name = os.environ.get("GITHUB_ACTOR")

    if not team_name:
        fail("GITHUB_ACTOR not found.")

    # =========================
    # Load CSVs
    # =========================
    submission = read_csv(submission_csv, "submission")
    labels = read_csv(labels_csv, "labels file")

    require_columns(submission, ["id", "label"], "submission")
    require_columns(labels, ["id", "label"], "labels file")

    duplicated = submission["id"][submission["id"].duplicated()].unique()
    if len(duplicated) > 0:
        fail(
            f"submission contains {len(duplicated)} duplicated id(s), "
            f"e.g. {list(duplicated[:5])}"
        )

    # =========================
    # Merge and evaluate
    # =========================
    labels = labels.rename(columns={"label": "true_label"})
    submission = submission.rename(columns={"label": "pred_label"})

    merged = pd.merge(labels, submission, on="id", how="left")

    unmatched = merged["pred_label"].isna()
    if unmatched.any():
        missing_ids = merged.loc[unmatched, "id"].tolist()
        fail(
            f"submission is missing predictions for {len(missing_ids)} test id(s), "
            f"e.g. {missing_ids[:5]}"
        )

    extra_ids = set(submission["id"]) - set(labels["id"])
    if extra_ids:
        print(
            f"Warning: submission contains {len(extra_ids)} id(s) that are not in the "
            f"test set, e.g. {sorted(extra_ids)[:5]}"
        )

    y_true = merged["true_label"]
    y_pred = merged["pred_label"]

    try:
        y_pred = y_pred.astype(y_true.dtype)
    except (TypeError, ValueError) as exc:
        fail(f"submission labels could not be interpreted as integers: {exc}")

    accuracy = round(accuracy_score(y_true, y_pred) * 100, 2)
    f1 = round(f1_score(y_true, y_pred, average="macro", zero_division=0) * 100, 2)

    print(f"Accuracy for {team_name}: {accuracy:.2f}%")
    print(f"F1 Score for {team_name}: {f1:.2f}%")

    new_entry = {
        'Team': team_name,
        'Accuracy': accuracy,
        'F1-Score': f1
    }

    # =========================
    # Load or create leaderboard
    # =========================
    if os.path.exists(leaderboard_file):
        try:
            leaderboard = pd.read_csv(leaderboard_file)
        except Exception as exc:
            fail(f"could not read leaderboard '{leaderboard_file}': {exc}")

        require_columns(leaderboard, ["Team"], "leaderboard")

        # 🔒 STRICT: only one submission allowed
        if team_name in leaderboard['Team'].values:
            fail(
                f"User '{team_name}' already submitted. Only first submission allowed."
            )
    else:
        leaderboard = pd.DataFrame(columns=['Team', 'Accuracy', 'F1-Score'])

    # =========================
    # Add entry
    # =========================
    leaderboard = pd.concat(
        [leaderboard, pd.DataFrame([new_entry])], ignore_index=True
    )

    # =========================
    # Sort by selected metric
    # =========================
    if metric not in leaderboard.columns:
        fail(f"Metric '{metric}' not found in leaderboard columns.")

    leaderboard = leaderboard.sort_values(by=metric, ascending=False)

    # =========================
    # Save leaderboard
    # =========================
    try:
        leaderboard.to_csv(leaderboard_file, index=False)
    except OSError as exc:
        fail(f"could not write leaderboard '{leaderboard_file}': {exc}")

    print(f"\n🏆 Leaderboard sorted by {metric}")
    print(leaderboard.to_string(index=False))


if __name__ == "__main__":
    main()
