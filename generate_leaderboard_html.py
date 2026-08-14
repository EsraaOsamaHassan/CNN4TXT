import pandas as pd

from leaderboard_utils import (
    ACCURACY_COLUMN,
    F1_COLUMN,
    load_leaderboard,
    metric_stats,
    sort_by_metric,
)

# 🔧 CHOOSE METRIC HERE: "accuracy" or "f1"
METRIC = "accuracy"   # change to "f1" when needed

df = load_leaderboard()

# Select metric column
metric_col = ACCURACY_COLUMN if METRIC.lower() == "accuracy" else F1_COLUMN

# Sort by chosen metric
df = sort_by_metric(df, metric_col).reset_index(drop=True)

# Ranking (Kaggle-style)
ranks = []
prev_score = None
prev_rank = 0
count = 0

for score in df[metric_col]:
    count += 1
    if score == prev_score:
        rank = prev_rank
    else:
        rank = count
    ranks.append(rank)
    prev_score = score
    prev_rank = rank

df["Rank"] = ranks

# Medal logic
def medal_by_rank(rank):
    if rank == 1:
        return "gold", "🥇"
    elif rank == 2:
        return "silver", "🥈"
    elif rank == 3:
        return "bronze", "🥉"
    else:
        return "", ""

df[["Class", "Medal"]] = df["Rank"].apply(lambda r: pd.Series(medal_by_rank(r)))

# Stats
participants = len(df)
acc_stats = metric_stats(df[ACCURACY_COLUMN])
f1_stats = metric_stats(df[F1_COLUMN])


def stats_line(label, stats, precision):
    return (
        f"<p><b>{label}:</b> "
        f"Max {stats['max']:.{precision}f} | Min {stats['min']:.{precision}f} | \n"
        f"Mean {stats['mean']:.{precision}f} | Median {stats['median']:.{precision}f} | "
        f"Std {stats['std']:.{precision}f}</p>"
    )

# HTML
html_content = f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title>Leaderboard</title>
<style>
body {{
    font-family: Arial;
    background: #f7fbff;
    color: black;
    text-align: center;
    padding: 30px;
}}

table {{
    border-collapse: collapse;
    width: 70%;
    margin: auto;
    background: white;
}}

th, td {{
    padding: 12px;
    border: 1px solid #ddd;
}}

th {{
    background: #eef5fb;
}}

tr:nth-child(even) {{
    background: #f4f7fa;
}}

.gold {{ background-color: #FFD700; font-weight: bold; }}
.silver {{ background-color: #C0C0C0; font-weight: bold; }}
.bronze {{ background-color: #CD7F32; font-weight: bold; }}

.stats {{
    margin-top: 40px;
}}
</style>
</head>

<body>

<h1>🏆 Leaderboard </h1>

<table>
<tr>
<th>Rank</th>
<th>Team</th>
<th>Accuracy</th>
<th>F1-score</th>
</tr>
"""

for _, row in df.iterrows():
    rank_display = f"{row['Medal']} {row['Rank']}" if row['Medal'] else row['Rank']

    html_content += f"""
    <tr class="{row['Class']}">
        <td>{rank_display}</td>
        <td>{row['Team']}</td>
        <td>{row[ACCURACY_COLUMN]:.2f}</td>
        <td>{row[F1_COLUMN]:.4f}</td>
    </tr>
    """

html_content += f"""
</table>

<div class="stats">
<h2>📊 Statistics</h2>

<p><b>Participants:</b> {participants}</p>

{stats_line('Accuracy', acc_stats, 2)}

{stats_line('F1-score', f1_stats, 4)}

</div>

</body>
</html>
"""

with open("index.html", "w", encoding="utf-8") as f:
    f.write(html_content)

print(f"✅ Leaderboard generated using {metric_col}")
