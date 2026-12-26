# Student performance analysis: full dataset

## Data cleanup
- Input records: **1,000,000**.
- Output records: **1,000,000**; exact duplicate rows removed: **0**.
- Numeric blanks or non-numeric entries are imputed with that column's median.
  - `weekly_self_study_hours`: 0 originally blank; 0 non-numeric; 0 imputed (median 15.000).
  - `attendance_percentage`: 0 originally blank; 0 non-numeric; 0 imputed (median 85.000).
  - `class_participation`: 0 originally blank; 0 non-numeric; 0 imputed (median 6.000).
  - `total_score`: 0 originally blank; 0 non-numeric; 0 imputed (median 87.500).
- Invalid/missing grade labels filled from `total_score`: **0**.
- Values outside documented metric ranges: **0**.
- Text fields were trimmed and grade labels normalized to uppercase.

## Average values
| Metric | Average |
|---|---:|
| `weekly_self_study_hours` | 15.029 |
| `attendance_percentage` | 84.711 |
| `class_participation` | 5.985 |
| `total_score` | 84.284 |

## Grade calculations
- Added `calculated_grade` from `total_score` using these bands: **A >= 85**, **B >= 70**, **C >= 55**, **D >= 40**, otherwise **F**.
- Kept the supplied `grade` values (after normalization); the comparison is retained in the cleaned file for auditability.
- Supplied and score-derived grades disagree on **2,095** records (0.210%). Supplied grade labels are retained for auditability. Any mismatch at a displayed cutoff may reflect grading from an unrounded source score.

### Supplied grade distribution
| Grade | Students | Share | Mean total score |
|---|---:|---:|---:|
| A | 548,644 | 54.86% | 96.042 |
| B | 258,174 | 25.82% | 77.947 |
| C | 141,980 | 14.20% | 63.565 |
| D | 44,998 | 4.50% | 49.380 |
| F | 6,204 | 0.62% | 35.474 |

## Performance insights
### Pearson correlation with total score
| Metric | Correlation |
|---|---:|
| `attendance_percentage` | -0.0010 |
| `class_participation` | +0.0007 |
| `weekly_self_study_hours` | +0.8122 |

- The strongest linear association among these measures is **weekly_self_study_hours** (r = +0.8122).
- Correlation describes association, not causation. Near-zero correlations should not be interpreted as proof that a metric has no effect.

## Charts
- `performance_charts/grade_distribution.png` - supplied grade counts.
- `performance_charts/average_score_by_grade.png` - mean total score by supplied grade.
- `performance_charts/metric_score_correlations.png` - Pearson correlations with total score.
- `performance_charts/metric_distributions.png` - distributions of all four numeric measures.
- `performance_charts/metrics_vs_score.png` - each input metric vs. total score, using a deterministic sample of 10,000 students.

## Calculation notes
- Averages use all 1,000,000 cleaned records in the full dataset analysis and are rounded to three decimal places in this summary.
- Grade percentages use the cleaned supplied `grade` field as the category.
- Correlations use pairwise Pearson correlation on the cleaned numeric columns.
- `attendance_percentage` range validation follows the observed dataset convention of 50-100.
