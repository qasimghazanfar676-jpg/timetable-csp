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
## Genetic Algorithm Preliminary Experiment

Dataset: Synthetic-30-seed-42
Population: 80
Maximum generations: 300
Crossover probability: 0.9
Mutation probability: 0.05
Tournament size: 3
Elite count: 2

| Seed | Hard Violations | Soft Penalty | Generations | Time (s) |
|---:|---:|---:|---:|---:|
| 42 | 0 | 0 | 194 | 3.381836 |
| 43 | 0 | 0 | 120 | 1.926681 |
| 44 | 0 | 0 | 299 | 4.496325 |
| 45 | 0 | 0 | 172 | 2.662713 |
| 46 | 0 | 0 | 267 | 3.975200 |

Success rate: 100%
Mean soft penalty: 0.0
Mean hard violations: 0.0
Mean execution time: 3.288551 seconds
Mean generations: 210.4

These results demonstrate optimal solutions under the
defined penalty function for this particular instance,
but do not guarantee GA optimality on other datasets.