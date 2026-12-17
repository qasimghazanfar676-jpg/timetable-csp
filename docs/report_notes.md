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
but do not guarantee GA optimality on other datasets
## Full Comparative Benchmarking

Eight algorithm configurations were evaluated on six
datasets using five repetitions per configuration.

Total experiments: 240
Nominal time limit: 3 seconds per run
Successful runs: 130/240

### Real SEECS Timetable Results

| Method | Success Rate | Mean Time (s) | Soft Penalty |
|---|---:|---:|---:|
| Original timetable | N/A | N/A | 27.0 |
| Baseline | 100% | 0.0291 | 105.0 |
| Forward Checking | 100% | 0.1127 | 109.0 |
| AC-3 Preprocessing | 100% | 0.1261 | 109.0 |
| MAC | 100% | 0.1167 | 109.0 |
| Genetic Algorithm | 100% | 3.0016 | 10.8 |

The Genetic Algorithm reduced the original timetable
penalty by 60% on average and 62.96% in its best run.

### Key Findings

- Baseline backtracking was fastest on the tested
  feasible instances.
- Forward Checking substantially reduced repeated
  domain calculations and candidate assignment attempts.
- Improved CSP configurations solved all feasible datasets.
- AC-3 performed no additional pruning on feasible datasets.
- GA achieved 100% success on the real, 30-session and
  60-session datasets.
- GA failed to establish feasibility on the 100-session
  and 150-session datasets within the configured budget.
- All configurations timed out on the impossible instance.
- MAC performed an average of 58,611.6 additional value
  removals on the impossible instance.

### Experimental Limitations

- Feasible datasets required zero CSP backtracks.
- CSP establishes feasibility while GA additionally
  optimizes solution quality.
- Synthetic dataset generation uses a fixed seed.
- Domain entries are not equivalent to physical RAM usage.
- Candidate assignment counts and GA fitness evaluations
  are not directly comparable.
- One 150-session GA run exceeded the nominal time limit,
  taking 7.708 seconds. This measurement was retained.
- Timeout enforcement is cooperative, not a strict deadline.
- Timetable quality improvements apply to the defined
  scoring function and modelled constraints.

### Motivation for Hybrid Optimization

CSP reliably establishes feasibility, while GA can improve
solution quality. A hybrid approach will combine these
strengths by using feasible CSP assignments to initialize
the optimization process..
## Timetable Scheduling Interface

The application uses Streamlit to provide an interactive
browser-based scheduling dashboard named SchedAI.

### Features

- Custom dataset creation and editing.
- JSON, Excel and CSV bundle importing.
- Downloadable dataset templates.
- Dataset validation and activation.
- Eight scheduling algorithm configurations.
- Configurable soft constraint weights.
- Weekly timetable visualization.
- Student group, instructor and classroom filtering.
- Hard constraint validation.
- Soft penalty breakdown.
- Benchmark visualization and convergence analysis.
- CSV and JSON timetable exports.

### Verification

All 193 automated tests passed.

Custom dataset scheduling and configurable penalty
calculations were verified through the browser interface.

### Limitations

- Imported datasets must follow the supported schema.
- Teaching periods currently use fixed hourly labels.
- Dataset input limits are 500 sessions and 100 rooms.
- These limits do not guarantee solver scalability.
- Active datasets are retained in browser session state.
- CSP evaluates soft preferences without optimizing them.
- GA performs soft constraint optimization.
- A valid timetable is not necessarily an optimal timetable.
## Hybrid CSP-GA Optimization

The hybrid algorithm uses CSP to establish a feasible
initial timetable, followed by evolutionary optimization
with feasibility-preserving crossover and mutation.

### Experimental Configuration

- Population size: 40
- Maximum generations: 200
- Crossover probability: 0.9
- Mutation probability: 0.05
- Nominal total time budget: 3 seconds
- Maximum CSP budget fraction: 0.7
- Seeds: 42, 43, 44, 45, 46
- Total experiments: 30

### Results

| Dataset | Success Rate | Initial Penalty | Final Mean Penalty | Improvement |
|---|---:|---:|---:|---:|
| Real SEECS (41) | 100% | 109 | 0.4 | 99.63% |
| Synthetic 30 | 100% | 37 | 0.6 | 98.38% |
| Synthetic 60 | 100% | 105 | 21.2 | 79.81% |
| Synthetic 100 | 100% | 196 | 109 | 44.39% |
| Synthetic 150 | 100% | 305 | 255 | 16.39% |
| Impossible 30 | 0% | N/A | N/A | N/A |

### Key Findings

- All 25 feasible experimental runs succeeded.
- Hybrid optimization retained zero hard violations.
- Hybrid achieved 100% success on the 100-session
  and 150-session datasets, where standalone GA failed.
- The real SEECS mean penalty decreased from the
  original reference of 27 to 0.4.
- This represents a 98.52% reduction under the
  defined soft constraint scoring function.
- Hybrid achieved a 96.30% lower mean penalty
  than standalone GA on the real dataset.
- Optimization effectiveness decreased as dataset
  size increased under the fixed time budget.

### Limitations

- Feasibility depends on the initial CSP phase succeeding.
- Feasibility-preserving moves can lead to local optima.
- Global optimality is not guaranteed in general.
- Time limits remain cooperative.
- Historical CSP and GA measurements were collected
  in separate experimental runs.
- Improvements apply only to the modelled constraints
  and selected soft constraint weights.

## Timetable Repair and Fresh-CSP Comparison

Repair uses local backtracking with MRV, preserving unaffected assignments.
When local repair cannot succeed it permits bounded additional moves. Among
solutions examined, it prioritizes the number of changed assignments and then
the weighted soft penalty. Its time and move limits mean global minimum-change
optimality is not guaranteed.

The updated T15 experiment compares the same 10 disruptions (five instructors,
five classrooms) affecting the 41-session original SEECS timetable. Both
algorithms receive a three-second cooperative budget and the same restriction;
the fresh CSP uses MRV, degree, LCV and forward checking with a restriction-aware
domain filter and no starting timetable. Every original schedule has at least
one conflict after the restriction, and each returned solution is independently
checked for completeness and zero modelled hard/restriction violations.

| Metric | Local repair | Fresh improved CSP |
|---|---:|---:|
| Valid results | 10/10 | 10/10 |
| Mean changed sessions | 1.0 | 39.1 |
| Mean preserved sessions | 40.0 | 1.9 |
| Mean soft penalty | 26.8 | 94.5 |

Repair changes 97.44% fewer assignments on average in this experiment. This
compares a disruption-aware search whose explicit objective is preservation
against a fresh CSP solver whose objective is feasibility, not optimization.
The recorded execution times are machine-dependent; reproduce with
`python -m ttsched.repair_experiment` and use the CSV for the actual run times.

## Failure and Difficulty Analysis

1. **Impossible 30-session instance.** All 30 sessions require a common instructor
   who has only 29 possible distinct periods. The pigeonhole argument establishes
   infeasibility independently of solver output. Historical T12 methods timed
   out; no invalid schedule was counted as a success. T14 hybrid also achieved
   0/5 successful runs. A timeout by itself is not an infeasibility proof.
2. **Feasible tight resource bottleneck.** Six sessions compete for six slots in
   one room; the last session in fixed variable order can use only slot zero.
   Fixed-order backtracking tries many alternatives before discovering that
   constraint. MRV plus forward checking places the forced session first. The
   controlled experiment records 1,587 candidate nodes and 261 backtracks for
   baseline vs 6 candidate nodes and zero backtracks for improved CSP. Maximum
   depth is six for both. Logical peak domain entries rise from 6 to 48,
   illustrating the time/space tradeoff. Both solutions are valid.
   Reproduce using `python -m ttsched.bottleneck_experiment`.
3. **GA scaling.** Standalone GA had no successful runs on the 100- and 150-session
   instances within the recorded three-second budget. Hybrid CSP–GA succeeded on
   all five repetitions of each. This supports feasibility-first initialization;
   it does not establish universal GA superiority or CSP optimality.

## Completeness and Optimality

Finite-domain exhaustive backtracking is complete if allowed to finish, including
with sound heuristics and sound domain pruning. Active time limits remove that
guarantee. First-feasible CSP does not minimize soft cost. GA is stochastic and
has no guarantee of finding feasibility or a global optimum. Hybrid preserves
feasibility once established, but can remain trapped in a local optimum. Repair
freezes unaffected sessions initially and uses a bounded extended search, so a
successful repair need not be globally minimal. A soft penalty of zero is
optimal for that specific nonnegative weighted objective, not for unmodelled
university preferences.

## Consistent improvement denominators

For the real dataset the hybrid mean penalty is 0.4. Relative to its initial
CSP score of 109, improvement is 99.63%; relative to the original university
timetable score of 27, improvement is 98.52%. Both numbers are correct with
different baselines; state the denominator explicitly.

## Private timetable persistence

Local Streamlit authentication uses bcrypt password hashing, SQLite parameterized
storage queries, server-side session state, and per-owner filtering for list,
load, rename, delete and revision creation. Imported backups are assigned to the
authenticated importer. Repaired versions preserve their parent schedule.
Account isolation and migration behaviors are covered by the existing
`test_auth.py` and `test_storage.py` suites. The user's pre-finalization
Windows run reported 275 passing tests. The additional finalization tests cover
restriction-aware solving, impossible filtered domains, restriction-aware
exports, and the feasible bottleneck; rerun the complete suite before release.
