import base64
import html
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
INPUT_FILE = BASE_DIR / "student_performance.csv"
CLEANED_FILE = BASE_DIR / "student_performance_cleaned.csv"
SUMMARY_FILE = BASE_DIR / "performance_summary.md"
CHART_DIR = BASE_DIR / "performance_charts"
DASHBOARD_FILE = BASE_DIR / "performance_dashboard.html"

NUMERIC_COLUMNS = [
    "weekly_self_study_hours",
    "attendance_percentage",
    "class_participation",
    "total_score",
]
REQUIRED_COLUMNS = ["student_id", *NUMERIC_COLUMNS, "grade"]
VALID_GRADES = {"A", "B", "C", "D", "F"}
GRADE_ORDER = ["A", "B", "C", "D", "F"]
GRADE_COLORS = {
    "A": "#2e8b57",
    "B": "#79a857",
    "C": "#e0b93b",
    "D": "#e58b3a",
    "F": "#c94c4c",
}


def grade_from_score(score):
    """Apply the explicit score bands used for the additional calculated grade."""
    if score >= 85:
        return "A"
    if score >= 70:
        return "B"
    if score >= 55:
        return "C"
    if score >= 40:
        return "D"
    return "F"


def format_number(value):
    return f"{value:,.3f}"


def analyze(source_df, cleaned_file, summary_file, chart_dir, scope_label):
    df = source_df.copy()
    missing_columns = sorted(set(REQUIRED_COLUMNS) - set(df.columns))
    if missing_columns:
        raise ValueError(f"Dataset is missing required columns: {missing_columns}")

    df = df[REQUIRED_COLUMNS].copy()
    initial_rows = len(df)

    for column in ["student_id", "grade"]:
        df[column] = df[column].astype("string").str.strip()

    missing_before = df.isna().sum()
    invalid_numeric = {}
    for column in NUMERIC_COLUMNS:
        original = df[column]
        converted = pd.to_numeric(original, errors="coerce")
        invalid_numeric[column] = int((original.notna() & converted.isna()).sum())
        df[column] = converted

    medians = {}
    imputed_counts = {}
    for column in NUMERIC_COLUMNS:
        if df[column].notna().sum() == 0:
            raise ValueError(f"Cannot impute {column}: the column has no numeric values.")
        medians[column] = float(df[column].median())
        imputed_counts[column] = int(df[column].isna().sum())
        df[column] = df[column].fillna(medians[column])

    missing_ids = int(df["student_id"].isna().sum() + df["student_id"].eq("").sum())
    if missing_ids:
        raise ValueError(
            f"Found {missing_ids} missing student IDs; refusing to invent identifiers."
        )

    duplicate_rows = int(df.duplicated().sum())
    if duplicate_rows:
        df = df.drop_duplicates().copy()

    range_limits = {
        "weekly_self_study_hours": (0, 40),
        "attendance_percentage": (50, 100),
        "class_participation": (0, 10),
        "total_score": (0, 100),
    }
    out_of_range = {}
    for column, (minimum, maximum) in range_limits.items():
        count = int((~df[column].between(minimum, maximum)).sum())
        out_of_range[column] = count
        if count:
            raise ValueError(
                f"Found {count} out-of-range values in {column}; "
                "review them rather than silently clipping valid-looking data."
            )

    calculated_grades = df["total_score"].map(grade_from_score)
    grade_values = df["grade"].str.upper()
    invalid_grade_mask = ~grade_values.isin(VALID_GRADES)
    invalid_grade_count = int(invalid_grade_mask.sum())
    grade_values = grade_values.mask(invalid_grade_mask, calculated_grades)
    df["grade"] = grade_values
    df["calculated_grade"] = calculated_grades

    grade_disagreements = int((df["grade"] != df["calculated_grade"]).sum())
    averages = df[NUMERIC_COLUMNS].mean()
    score_by_grade = (
        df.groupby("grade", observed=False)["total_score"]
        .agg(["count", "mean"])
        .reindex(GRADE_ORDER)
    )
    grade_counts = df["grade"].value_counts().reindex(GRADE_ORDER, fill_value=0)
    grade_percentages = grade_counts / len(df) * 100
    correlations = df[NUMERIC_COLUMNS[:-1]].corrwith(df["total_score"])

    cleaned_file.parent.mkdir(parents=True, exist_ok=True)
    chart_dir.mkdir(parents=True, exist_ok=True)
    df.to_csv(cleaned_file, index=False, float_format="%.6g")

    plt.figure(figsize=(8, 5))
    plt.bar(
        GRADE_ORDER,
        grade_counts,
        color=[GRADE_COLORS[grade] for grade in GRADE_ORDER],
    )
    plt.title("Student grade distribution")
    plt.xlabel("Reported grade")
    plt.ylabel("Number of students")
    plt.grid(axis="y", alpha=0.25)
    plt.tight_layout()
    plt.savefig(chart_dir / "grade_distribution.png", dpi=160)
    plt.close()

    means = score_by_grade["mean"].dropna().reindex(GRADE_ORDER)
    plt.figure(figsize=(8, 5))
    plt.bar(
        means.index,
        means.values,
        color=[GRADE_COLORS[grade] for grade in means.index],
    )
    plt.title("Average total score by reported grade")
    plt.xlabel("Reported grade")
    plt.ylabel("Average total score")
    plt.ylim(0, 100)
    plt.grid(axis="y", alpha=0.25)
    plt.tight_layout()
    plt.savefig(chart_dir / "average_score_by_grade.png", dpi=160)
    plt.close()

    correlations = correlations.sort_values()
    plt.figure(figsize=(8, 5))
    colors = ["#c94c4c" if value < 0 else "#3978a8" for value in correlations]
    plt.barh(correlations.index, correlations.values, color=colors)
    plt.axvline(0, color="black", linewidth=0.8)
    plt.title("Correlation of student metrics with total score")
    plt.xlabel("Pearson correlation")
    plt.xlim(-1, 1)
    plt.grid(axis="x", alpha=0.25)
    plt.tight_layout()
    plt.savefig(chart_dir / "metric_score_correlations.png", dpi=160)
    plt.close()

    figure, axes = plt.subplots(2, 2, figsize=(11, 8))
    for axis, column in zip(axes.flat, NUMERIC_COLUMNS):
        axis.hist(df[column], bins=30, color="#3978a8", alpha=0.85)
        axis.set_title(column.replace("_", " ").title())
        axis.set_ylabel("Students")
        axis.grid(axis="y", alpha=0.2)
    figure.suptitle("Distribution of all numeric measures")
    figure.tight_layout()
    figure.savefig(chart_dir / "metric_distributions.png", dpi=160)
    plt.close(figure)

    sample = df.sample(n=min(10_000, len(df)), random_state=42)
    feature_columns = NUMERIC_COLUMNS[:-1]
    figure, axes = plt.subplots(1, len(feature_columns), figsize=(15, 4.5))
    for axis, column in zip(axes, feature_columns):
        axis.scatter(
            sample[column],
            sample["total_score"],
            alpha=0.22,
            s=9,
            color="#3978a8",
            edgecolors="none",
        )
        axis.set_title(column.replace("_", " ").title())
        axis.set_xlabel(column.replace("_", " ").title())
        axis.set_ylabel("Total score")
        axis.grid(alpha=0.2)
    figure.suptitle("Each student metric vs. total score")
    figure.tight_layout()
    figure.savefig(chart_dir / "metrics_vs_score.png", dpi=160)
    plt.close(figure)

    strongest_metric = correlations.abs().idxmax()
    strongest_correlation = float(correlations[strongest_metric])
    summary = [
        f"# Student performance analysis: {scope_label}",
        "",
        "## Data cleanup",
        f"- Input records: **{initial_rows:,}**.",
        f"- Output records: **{len(df):,}**; exact duplicate rows removed: **{duplicate_rows:,}**.",
        "- Numeric blanks or non-numeric entries are imputed with that column's median.",
    ]
    for column in NUMERIC_COLUMNS:
        summary.append(
            f"  - `{column}`: {int(missing_before[column]):,} originally blank; "
            f"{invalid_numeric[column]:,} non-numeric; "
            f"{imputed_counts[column]:,} imputed (median {format_number(medians[column])})."
        )
    summary.extend(
        [
            f"- Invalid/missing grade labels filled from `total_score`: **{invalid_grade_count:,}**.",
            f"- Values outside documented metric ranges: **{sum(out_of_range.values()):,}**.",
            "- Text fields were trimmed and grade labels normalized to uppercase.",
            "",
            "## Average values",
            "| Metric | Average |",
            "|---|---:|",
        ]
    )
    for column, average in averages.items():
        summary.append(f"| `{column}` | {format_number(float(average))} |")

    summary.extend(
        [
            "",
            "## Grade calculations",
            "- Added `calculated_grade` from `total_score` using these bands: "
            "**A >= 85**, **B >= 70**, **C >= 55**, **D >= 40**, otherwise **F**.",
            "- Kept the supplied `grade` values (after normalization); "
            "the comparison is retained in the cleaned file for auditability.",
            f"- Supplied and score-derived grades disagree on **{grade_disagreements:,}** "
            f"records ({grade_disagreements / len(df) * 100:.3f}%). "
            "Supplied grade labels are retained for auditability. Any mismatch at a "
            "displayed cutoff may reflect grading from an unrounded source score.",
            "",
            "### Supplied grade distribution",
            "| Grade | Students | Share | Mean total score |",
            "|---|---:|---:|---:|",
        ]
    )
    for grade in GRADE_ORDER:
        count = int(grade_counts[grade])
        mean = score_by_grade.loc[grade, "mean"]
        mean_text = format_number(float(mean)) if pd.notna(mean) else "N/A"
        summary.append(
            f"| {grade} | {count:,} | {grade_percentages[grade]:.2f}% | {mean_text} |"
        )

    summary.extend(
        [
            "",
            "## Performance insights",
            "### Pearson correlation with total score",
            "| Metric | Correlation |",
            "|---|---:|",
        ]
    )
    for metric, correlation in correlations.items():
        summary.append(f"| `{metric}` | {correlation:+.4f} |")
    summary.extend(
        [
            "",
            f"- The strongest linear association among these measures is **{strongest_metric}** "
            f"(r = {strongest_correlation:+.4f}).",
            "- Correlation describes association, not causation. Near-zero correlations "
            "should not be interpreted as proof that a metric has no effect.",
            "",
            "## Charts",
            f"- `{chart_dir.name}/grade_distribution.png` - supplied grade counts.",
            f"- `{chart_dir.name}/average_score_by_grade.png` - mean total score by supplied grade.",
            f"- `{chart_dir.name}/metric_score_correlations.png` - Pearson correlations with total score.",
            f"- `{chart_dir.name}/metric_distributions.png` - distributions of all four numeric measures.",
            f"- `{chart_dir.name}/metrics_vs_score.png` - each input metric vs. total score, using "
            f"a deterministic sample of {min(10_000, len(df)):,} students.",
            "",
            "## Calculation notes",
            f"- Averages use all {len(df):,} cleaned records in the {scope_label} analysis "
            "and are rounded to three decimal places in this summary.",
            "- Grade percentages use the cleaned supplied `grade` field as the category.",
            "- Correlations use pairwise Pearson correlation on the cleaned numeric columns.",
            "- `attendance_percentage` range validation follows the observed dataset convention of 50-100.",
        ]
    )

    report = "\n".join(summary) + "\n"
    summary_file.write_text(report, encoding="utf-8")
    print(report)
    print(f"Cleaned dataset: {cleaned_file}")
    print(f"Summary: {summary_file}")
    print(f"Charts: {chart_dir}")
    return {
        "scope": scope_label,
        "row_count": len(df),
        "averages": {name: float(value) for name, value in averages.items()},
        "grade_counts": {grade: int(grade_counts[grade]) for grade in GRADE_ORDER},
        "grade_percentages": {
            grade: float(grade_percentages[grade]) for grade in GRADE_ORDER
        },
        "score_by_grade": {
            grade: (
                float(score_by_grade.loc[grade, "mean"])
                if pd.notna(score_by_grade.loc[grade, "mean"])
                else None
            )
            for grade in GRADE_ORDER
        },
        "correlations": {
            metric: float(value) for metric, value in correlations.items()
        },
        "grade_disagreements": grade_disagreements,
        "imputed_values": sum(imputed_counts.values()),
        "duplicate_rows_removed": duplicate_rows,
        "chart_dir": chart_dir,
    }


def build_dashboard(analyses):
    variables = [
        ("student_id", "Student identifier; not used as a performance measure."),
        ("weekly_self_study_hours", "Weekly hours of self-study; range checked as 0-40."),
        ("attendance_percentage", "Attendance percentage; range checked as 50-100."),
        ("class_participation", "Participation measure; range checked as 0-10."),
        ("total_score", "Total score; range checked as 0-100 and used for averages and correlations."),
        ("grade", "Supplied grade label; retained and summarized as provided."),
        (
            "calculated_grade",
            "Additional grade from total_score: A >= 85, B >= 70, C >= 55, D >= 40, otherwise F.",
        ),
    ]

    def chart_image(chart_dir, filename, alt):
        image_data = base64.b64encode((chart_dir / filename).read_bytes()).decode("ascii")
        return (
            f'<figure><img src="data:image/png;base64,{image_data}" '
            f'alt="{html.escape(alt, quote=True)}"><figcaption>'
            f"{html.escape(alt)}</figcaption></figure>"
        )

    def render_panel(analysis, panel_id):
        panel_visibility = "" if panel_id == "full-data" else " hidden"
        averages = analysis["averages"]
        cards = [
            ("Students", f'{analysis["row_count"]:,}'),
            ("Average total score", f'{averages["total_score"]:.2f}'),
            ("Average study hours/week", f'{averages["weekly_self_study_hours"]:.2f}'),
            ("Average attendance", f'{averages["attendance_percentage"]:.2f}%'),
            ("Average participation", f'{averages["class_participation"]:.2f}'),
            ("Grade disagreements", f'{analysis["grade_disagreements"]:,}'),
        ]
        card_html = "".join(
            f'<article class="card"><span>{html.escape(label)}</span>'
            f"<strong>{html.escape(value)}</strong></article>"
            for label, value in cards
        )
        grade_rows = ""
        for grade in GRADE_ORDER:
            mean_score = analysis["score_by_grade"][grade]
            mean_text = f"{mean_score:.2f}" if mean_score is not None else "N/A"
            grade_rows += (
                "<tr>"
                f"<td>{grade}</td>"
                f'<td>{analysis["grade_counts"][grade]:,}</td>'
                f'<td>{analysis["grade_percentages"][grade]:.2f}%</td>'
                f"<td>{mean_text}</td>"
                "</tr>"
            )
        correlation_rows = "".join(
            f"<tr><td>{html.escape(metric.replace('_', ' ').title())}</td>"
            f"<td>{value:+.4f}</td></tr>"
            for metric, value in sorted(
                analysis["correlations"].items(), key=lambda pair: abs(pair[1]), reverse=True
            )
        )
        chart_dir = analysis["chart_dir"]
        charts = "".join(
            [
                chart_image(chart_dir, "grade_distribution.png", "Supplied grade counts"),
                chart_image(chart_dir, "average_score_by_grade.png", "Average total score by supplied grade"),
                chart_image(chart_dir, "metric_score_correlations.png", "Correlation with total score"),
                chart_image(chart_dir, "metric_distributions.png", "Distribution of numeric measures"),
                chart_image(chart_dir, "metrics_vs_score.png", "Student measures compared with total score"),
            ]
        )
        return (
            f'<section class="scope-panel" id="{panel_id}" '
            f'aria-label="{html.escape(analysis["scope"])} results"{panel_visibility}>'
            f'<h2>{html.escape(analysis["scope"])} overview</h2>'
            f'<div class="cards">{card_html}</div>'
            '<div class="tables">'
            '<section class="table-card"><h3>Grade summary</h3>'
            '<table><thead><tr><th>Grade</th><th>Students</th><th>Share</th>'
            f"<th>Mean score</th></tr></thead><tbody>{grade_rows}</tbody></table></section>"
            '<section class="table-card"><h3>Correlation with total score</h3>'
            '<table><thead><tr><th>Measure</th><th>Pearson r</th></tr></thead>'
            f"<tbody>{correlation_rows}</tbody></table></section></div>"
            f'<div class="charts">{charts}</div>'
            '<p class="note">Correlation indicates association, not causation. '
            "For the full dataset, scatter charts use a reproducible sample of up to 10,000 rows.</p>"
            "</section>"
        )

    variable_rows = "".join(
        f"<tr><td><code>{html.escape(name)}</code></td>"
        f"<td>{html.escape(description)}</td></tr>"
        for name, description in variables
    )
    panels = "".join(
        render_panel(analysis, panel_id)
        for analysis, panel_id in zip(analyses, ("full-data", "first-100"))
    )
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Student Performance Dashboard</title>
<style>
:root {{ color-scheme: light; --ink:#1d2939; --muted:#667085; --line:#e4e7ec; --blue:#175cd3; --surface:#fff; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:#f4f7fb; color:var(--ink); font:15px/1.5 "Segoe UI",Arial,sans-serif; }}
header {{ padding:32px max(24px,calc((100vw - 1200px)/2)); background:linear-gradient(120deg,#102a43,#175cd3); color:white; }}
header h1 {{ margin:0 0 6px; font-size:clamp(25px,4vw,36px); }}
header p {{ margin:0; color:#d7e5ff; }}
main {{ max-width:1200px; margin:24px auto 60px; padding:0 20px; }}
.toolbar {{ display:flex; gap:10px; flex-wrap:wrap; margin-bottom:18px; }}
button {{ border:1px solid #cbd5e1; border-radius:8px; padding:10px 16px; background:white; color:var(--ink); font:inherit; cursor:pointer; }}
button[aria-pressed="true"] {{ border-color:var(--blue); background:var(--blue); color:white; }}
h2 {{ margin:12px 0 16px; font-size:24px; }}
h3 {{ margin:0 0 12px; font-size:17px; }}
.cards {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(160px,1fr)); gap:12px; }}
.card,.table-card,.variables,figure {{ border:1px solid var(--line); border-radius:12px; background:var(--surface); box-shadow:0 2px 6px #1018280a; }}
.card {{ min-height:100px; padding:16px; display:flex; flex-direction:column; justify-content:space-between; }}
.card span {{ color:var(--muted); font-size:13px; }}
.card strong {{ font-size:25px; }}
.tables {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(320px,1fr)); gap:14px; margin:18px 0; }}
.table-card,.variables {{ padding:18px; overflow-x:auto; }}
table {{ width:100%; border-collapse:collapse; text-align:left; }}
th,td {{ padding:9px 8px; border-bottom:1px solid var(--line); }}
th {{ color:var(--muted); font-size:12px; text-transform:uppercase; letter-spacing:.04em; }}
.charts {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,480px),1fr)); gap:14px; }}
figure {{ margin:0; padding:12px; }}
figure img {{ display:block; width:100%; height:auto; }}
figcaption {{ padding:8px 4px 2px; color:var(--muted); font-size:13px; }}
.variables {{ margin-top:24px; }}
.note {{ color:var(--muted); font-size:13px; }}
.scope-panel[hidden] {{ display:none; }}
footer {{ max-width:1200px; margin:0 auto; padding:0 20px 30px; color:var(--muted); font-size:13px; }}
@media(max-width:600px) {{ header {{ padding:24px 20px; }} .tables {{ grid-template-columns:1fr; }} }}
</style>
</head>
<body>
<header><h1>Student Performance Dashboard</h1>
<p>Cleaned dataset calculations, grade summaries, and performance relationships</p></header>
<main>
<nav class="toolbar" aria-label="Dataset scope">
<button type="button" class="scope-button" data-panel="full-data" aria-pressed="true">Full dataset</button>
<button type="button" class="scope-button" data-panel="first-100" aria-pressed="false">First 100 rows</button>
</nav>
{panels}
<section class="variables"><h2>Variables and calculations</h2>
<table><thead><tr><th>Variable</th><th>Meaning / use</th></tr></thead>
<tbody>{variable_rows}</tbody></table>
<p class="note">Numeric blanks/non-numeric values are median-imputed; this source contained none.
Supplied grades are kept. Calculated grades use the displayed score bands above.</p></section>
</main>
<footer>Generated locally from student_performance.csv. No external scripts or network connection required.</footer>
<script>
document.querySelectorAll(".scope-button").forEach(function(button) {{
  button.addEventListener("click", function() {{
    document.querySelectorAll(".scope-button").forEach(function(item) {{
      item.setAttribute("aria-pressed", item === button ? "true" : "false");
    }});
    document.querySelectorAll(".scope-panel").forEach(function(panel) {{
      panel.hidden = panel.id !== button.dataset.panel;
    }});
  }});
}});
</script>
</body>
</html>
"""
    DASHBOARD_FILE.write_text(page, encoding="utf-8")
    print(f"Dashboard: {DASHBOARD_FILE}")


def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Dataset not found: {INPUT_FILE}")

    source_df = pd.read_csv(INPUT_FILE)
    full_analysis = analyze(
        source_df,
        CLEANED_FILE,
        SUMMARY_FILE,
        CHART_DIR,
        "full dataset",
    )
    first_100_analysis = analyze(
        source_df.head(100),
        BASE_DIR / "student_performance_first_100_cleaned.csv",
        BASE_DIR / "performance_summary_first_100.md",
        BASE_DIR / "performance_charts_first_100",
        "first 100 rows",
    )
    build_dashboard([full_analysis, first_100_analysis])


if __name__ == "__main__":
    main()