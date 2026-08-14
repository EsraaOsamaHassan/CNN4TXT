import pandas as pd
import pytest

LEADERBOARD = "final_leaderboard.csv"


def write_csvs(tmp_path, pred_labels, true_labels=(0, 1, 2, 3)):
    ids = [f"img_{i}.JPG" for i in range(len(true_labels))]
    pd.DataFrame({"id": ids, "label": list(true_labels)}).to_csv(tmp_path / "labels.csv", index=False)
    pd.DataFrame({"id": ids, "label": list(pred_labels)}).to_csv(
        tmp_path / "submission.csv", index=False
    )
    return tmp_path / "submission.csv", tmp_path / "labels.csv"


@pytest.fixture
def evaluate(tmp_path, script_runner):
    def run(pred_labels, true_labels=(0, 1, 2, 3), actor="team_a"):
        submission, labels = write_csvs(tmp_path, pred_labels, true_labels)
        return script_runner(
            "evaluate.py",
            argv=[submission, labels],
            cwd=tmp_path,
            env={"GITHUB_ACTOR": actor},
        )

    return run


def test_perfect_submission_creates_leaderboard_entry(tmp_path, evaluate, capsys):
    assert evaluate([0, 1, 2, 3]) == 0

    out = capsys.readouterr().out
    assert "Accuracy for team_a: 100.00%" in out
    assert "F1 Score for team_a: 100.00%" in out

    leaderboard = pd.read_csv(tmp_path / LEADERBOARD)
    assert list(leaderboard.columns) == ["Team", "Accuracy", "F1-Score"]
    assert leaderboard.to_dict("records") == [
        {"Team": "team_a", "Accuracy": 100.0, "F1-Score": 100.0}
    ]


def test_metrics_are_rounded_percentages(tmp_path, evaluate):
    assert evaluate([0, 1, 2, 0]) == 0

    row = pd.read_csv(tmp_path / LEADERBOARD).iloc[0]
    assert row["Accuracy"] == 75.0
    assert row["F1-Score"] == pytest.approx(66.67, abs=0.01)


def test_only_ids_present_in_both_files_are_scored(tmp_path, script_runner):
    pd.DataFrame({"id": ["a.JPG", "b.JPG"], "label": [0, 1]}).to_csv(
        tmp_path / "labels.csv", index=False
    )
    pd.DataFrame({"id": ["b.JPG", "zzz.JPG"], "label": [1, 9]}).to_csv(
        tmp_path / "submission.csv", index=False
    )

    assert (
        script_runner(
            "evaluate.py",
            argv=[tmp_path / "submission.csv", tmp_path / "labels.csv"],
            cwd=tmp_path,
            env={"GITHUB_ACTOR": "team_a"},
        )
        == 0
    )

    assert pd.read_csv(tmp_path / LEADERBOARD).iloc[0]["Accuracy"] == 100.0


def test_second_submission_from_same_team_is_rejected(tmp_path, evaluate, capsys):
    assert evaluate([0, 1, 2, 3]) == 0
    capsys.readouterr()

    assert evaluate([0, 0, 0, 0]) == 1

    assert "already submitted" in capsys.readouterr().out
    leaderboard = pd.read_csv(tmp_path / LEADERBOARD)
    assert len(leaderboard) == 1
    assert leaderboard.iloc[0]["Accuracy"] == 100.0


def test_leaderboard_is_sorted_by_f1_descending(tmp_path, evaluate):
    assert evaluate([0, 0, 0, 3], actor="weak") == 0
    assert evaluate([0, 1, 2, 3], actor="strong") == 0
    assert evaluate([0, 1, 2, 0], actor="middle") == 0

    leaderboard = pd.read_csv(tmp_path / LEADERBOARD)
    assert list(leaderboard["Team"]) == ["strong", "middle", "weak"]
    assert list(leaderboard["F1-Score"]) == sorted(leaderboard["F1-Score"], reverse=True)


def test_legacy_leaderboard_without_f1_column_gains_it(tmp_path, evaluate):
    pd.DataFrame({"Team": ["old"], "Accuracy": [50.0]}).to_csv(
        tmp_path / LEADERBOARD, index=False
    )

    assert evaluate([0, 1, 2, 3]) == 0

    leaderboard = pd.read_csv(tmp_path / LEADERBOARD)
    assert list(leaderboard["Team"]) == ["team_a", "old"]
    assert pd.isna(leaderboard.set_index("Team").loc["old", "F1-Score"])


def test_missing_arguments_exit_with_usage(tmp_path, script_runner, capsys):
    assert script_runner("evaluate.py", argv=["submission.csv"], cwd=tmp_path) == 1
    assert "Usage: python evaluate.py" in capsys.readouterr().out


def test_missing_github_actor_exits(tmp_path, script_runner, monkeypatch, capsys):
    submission, labels = write_csvs(tmp_path, [0, 1, 2, 3])
    monkeypatch.delenv("GITHUB_ACTOR", raising=False)

    assert script_runner("evaluate.py", argv=[submission, labels], cwd=tmp_path) == 1
    assert "GITHUB_ACTOR not found" in capsys.readouterr().out
