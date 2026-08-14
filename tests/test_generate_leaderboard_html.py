import pandas as pd
import pytest

SCRIPT = "generate_leaderboard_html.py"


@pytest.fixture
def generate(tmp_path, script_runner):
    def run(rows, columns=("Team", "Accuracy", "F1-Score")):
        pd.DataFrame(rows, columns=list(columns)).to_csv(
            tmp_path / "final_leaderboard.csv", index=False
        )
        code = script_runner(SCRIPT, cwd=tmp_path)
        assert code == 0
        return (tmp_path / "index.html").read_text(encoding="utf-8")

    return run


def test_rows_are_ordered_by_accuracy_descending(generate):
    html = generate([("low", 10.0, 5.0), ("high", 90.0, 80.0), ("mid", 50.0, 40.0)])

    assert html.index("high") < html.index("mid") < html.index("low")


def test_top_three_ranks_get_medal_classes(generate):
    html = generate(
        [
            ("first", 90.0, 80.0),
            ("second", 80.0, 70.0),
            ("third", 70.0, 60.0),
            ("fourth", 60.0, 50.0),
        ]
    )

    assert '<tr class="gold">' in html
    assert '<tr class="silver">' in html
    assert '<tr class="bronze">' in html
    assert "🥇 1" in html and "🥈 2" in html and "🥉 3" in html
    assert html.count('<tr class="">') == 1


def test_ties_share_a_rank_and_skip_the_next_one(generate):
    html = generate([("a", 90.0, 80.0), ("b", 90.0, 70.0), ("c", 50.0, 40.0)])

    rows = [row for row in html.split("<tr")[2:]]
    assert "🥇 1" in rows[0]
    assert "🥇 1" in rows[1]
    assert "🥉 3" in rows[2]


def test_scores_are_formatted_with_expected_precision(generate):
    html = generate([("team", 66.666, 55.5555)])

    assert "<td>66.67</td>" in html
    assert "<td>55.5555</td>" in html


def test_statistics_block_reports_participants_and_aggregates(generate):
    html = generate([("a", 100.0, 90.0), ("b", 50.0, 40.0)])

    assert "<b>Participants:</b> 2" in html
    assert "Max 100.00 | Min 50.00 | \nMean 75.00 | Median 75.00 | Std 35.36" in html
    assert "Max 90.0000 | Min 40.0000 | \nMean 65.0000 | Median 65.0000 | Std 35.3553" in html


def test_lowercase_f1_score_column_is_accepted(generate):
    html = generate([("team", 80.0, 70.0)], columns=("Team", "Accuracy", "F1-score"))

    assert "<td>70.0000</td>" in html


def test_missing_f1_column_fails_loudly(tmp_path, script_runner):
    pd.DataFrame([("team", 80.0)], columns=["Team", "Accuracy"]).to_csv(
        tmp_path / "final_leaderboard.csv", index=False
    )

    with pytest.raises(AssertionError, match="Missing F1 column"):
        script_runner(SCRIPT, cwd=tmp_path)


def test_missing_accuracy_column_fails_loudly(tmp_path, script_runner):
    pd.DataFrame([("team", 70.0)], columns=["Team", "F1-Score"]).to_csv(
        tmp_path / "final_leaderboard.csv", index=False
    )

    with pytest.raises(AssertionError):
        script_runner(SCRIPT, cwd=tmp_path)


def test_generated_html_is_a_complete_document(generate):
    html = generate([("team", 80.0, 70.0)])

    assert html.lstrip().startswith("<!DOCTYPE html>")
    assert html.rstrip().endswith("</html>")
    assert html.count("<table>") == 1 and html.count("</table>") == 1
