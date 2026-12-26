# Student performance analysis: first 100 rows

## Data cleanup
- Input records: **100**.
- Output records: **100**; exact duplicate rows removed: **0**.
- Numeric blanks or non-numeric entries are imputed with that column's median.
  - `weekly_self_study_hours`: 0 originally blank; 0 non-numeric; 0 imputed (median 14.100).
  - `attendance_percentage`: 0 originally blank; 0 non-numeric; 0 imputed (median 83.800).
  - `class_participation`: 0 originally blank; 0 non-numeric; 0 imputed (median 6.000).
  - `total_score`: 0 originally blank; 0 non-numeric; 0 imputed (median 83.950).
- Invalid/missing grade labels filled from `total_score`: **0**.
- Values outside documented metric ranges: **0**.
- Text fields were trimmed and grade labels normalized to uppercase.

## Average values
| Metric | Average |
|---|---:|
| `weekly_self_study_hours` | 14.312 |
| `attendance_percentage` | 83.872 |
| `class_participation` | 6.047 |
| `total_score` | 82.689 |

## Grade calculations
- Added `calculated_grade` from `total_score` using these bands: **A >= 85**, **B >= 70**, **C >= 55**, **D >= 40**, otherwise **F**.
- Kept the supplied `grade` values (after normalization); the comparison is retained in the cleaned file for auditability.
- Supplied and score-derived grades disagree on **0** records (0.000%). Supplied grade labels are retained for auditability. Any mismatch at a displayed cutoff may reflect grading from an unrounded source score.

### Supplied grade distribution
| Grade | Students | Share | Mean total score |
|---|---:|---:|---:|
| A | 48 | 48.00% | 96.433 |
| B | 27 | 27.00% | 77.978 |
| C | 20 | 20.00% | 63.970 |
| D | 5 | 5.00% | 51.060 |
| F | 0 | 0.00% | N/A |

## Performance insights
### Pearson correlation with total score
| Metric | Correlation |
|---|---:|
| `attendance_percentage` | -0.0599 |
| `class_participation` | +0.0028 |
| `weekly_self_study_hours` | +0.8180 |

- The strongest linear association among these measures is **weekly_self_study_hours** (r = +0.8180).
- Correlation describes association, not causation. Near-zero correlations should not be interpreted as proof that a metric has no effect.

## Charts
- `performance_charts_first_100/grade_distribution.png` - supplied grade counts.
- `performance_charts_first_100/average_score_by_grade.png` - mean total score by supplied grade.
- `performance_charts_first_100/metric_score_correlations.png` - Pearson correlations with total score.
- `performance_charts_first_100/metric_distributions.png` - distributions of all four numeric measures.
- `performance_charts_first_100/metrics_vs_score.png` - each input metric vs. total score, using a deterministic sample of 100 students.

## Calculation notes
- Averages use all 100 cleaned records in the first 100 rows analysis and are rounded to three decimal places in this summary.
- Grade percentages use the cleaned supplied `grade` field as the category.
- Correlations use pairwise Pearson correlation on the cleaned numeric columns.
- `attendance_percentage` range validation follows the observed dataset convention of 50-100.
