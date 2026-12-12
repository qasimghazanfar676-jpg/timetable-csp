# CS272 Project Report Notes

## Soft Constraint Scoring

Timetable quality is evaluated using a weighted
sum of soft-constraint penalties.

| Constraint | Default Weight |
|---|---:|
| Student idle gaps | 3 |
| Instructor idle gaps | 2 |
| Early classes | 1 |
| Late classes | 1 |
| Course distribution | 2 |

Lower total penalty indicates better timetable quality.

Weights are configurable design parameters rather
than empirically established university preferences.

Lunch breaks are excluded from idle-gap calculations.

Multi-period sessions occupy every consecutive period.

Course distribution penalizes additional sessions of
the same course group occurring on the same day.

Student idle gaps are measured using modelled student
groups because individual elective enrollment data
is unavailable.

Hard constraint validity is evaluated separately.

## Real Timetable Reference Score

The original SEECS Fall 2026 timetable contains 41
sessions and zero modelled hard constraint violations.

| Constraint | Count | Weighted Penalty |
|---|---:|---:|
| Student gaps | 0 | 0 |
| Instructor gaps | 3 | 6 |
| Early classes | 10 | 10 |
| Late classes | 11 | 11 |
| Course distribution | 0 | 0 |
| Total | | 27 |

The reference soft penalty is 27.0.
This score is used for subsequent optimization comparisons.