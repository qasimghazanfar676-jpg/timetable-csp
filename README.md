# SchedAI — Constraint-Based University Timetable Scheduler

CS272 Artificial Intelligence Semester Project | NUST SEECS | BSAI-2k25 | Fall 2026

## Overview

SchedAI models university class scheduling as a constraint satisfaction problem (CSP)
and compares systematic search with evolutionary optimization. It includes the real
SEECS 41-session timetable, reproducible synthetic instances, custom dataset import,
an interactive timetable dashboard, disruption repair and a private timetable library.

## Algorithms

- Fixed-order baseline backtracking
- MRV, degree heuristic and least constraining value (LCV)
- Forward checking, AC-3 preprocessing and maintaining arc consistency (MAC)
- Genetic algorithm (GA) with weighted soft-constraint fitness
- Hybrid CSP–GA optimization
- Local/extended CSP repair with preference for fewer changed assignments

Hard constraints cover resource clashes, available teaching periods, instructor
availability, room type and known capacity. Soft weights can be configured separately.

## Quick start (Windows PowerShell)

From the repository root, using the documented Python 3.14.5 environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -q
python -m streamlit run app.py
```

Open the URL printed by Streamlit (normally http://localhost:8501). Create a
local account, sign in, load the original SEECS timetable or create a dataset,
select an algorithm, and generate/export a schedule. Use Timetable Repair to
add a disruption, inspect conflicts, run repair and save a new version.

Private schedules are persisted to `instance/timetables.db`, which is ignored
by Git. Each account sees only its own saved schedules. Backups can be explicitly
exported and imported. Legacy ownerless records are preserved but not displayed
to accounts; there is intentionally no automatic assignment to a new account.

## Reproduce the experiments

Run these from the repository root. Full benchmark runs can take several minutes.
Existing recorded data are included under `results/`.

```powershell
python -m ttsched.full_benchmark --quick
python -m ttsched.full_benchmark --time-limit 3
python -m ttsched.plots
python -m ttsched.hybrid_experiment
python -m ttsched.hybrid_plots
python -m ttsched.repair_experiment
python -m ttsched.bottleneck_experiment
```

- T12: eight algorithm configurations, six datasets, five repetitions (240 runs).
- T14: CSP–GA hybrid, 30 runs; all 25 feasible runs succeeded.
- T15: 10 disruption cases, paired local repair and fresh improved CSP solves.
- Bottleneck: a controlled tight-room case illustrating search-order costs.

See `docs/report_notes.md` and `docs/limitations.md` for interpretation.
Wall-clock time varies by machine; domain entries are a logical space proxy,
not measured process RAM. Historic T12/T14 results were collected separately.
A timeout is not proof of infeasibility.

## Organization

| Path | Role |
| --- | --- |
| `app.py` | Streamlit application |
| `ttsched/` | Domain model, CSP, GA, hybrid, repair, data, storage, experiments |
| `data/` | Real timetable dataset and schema |
| `tests/` | Automated unit and integration tests |
| `results/` | Recorded CSV results and plots |
| `docs/` | Report notes, limitations, demo and AI usage log |

## Scope and AI declaration

The real dataset covers only the modelled seventh-semester SEECS sections and
does not establish university-wide feasibility. The authentication/library
feature is intended for the local academic demo, not a hardened public service.
See `docs/AI_USAGE.md` for generative AI assistance and student verification.
