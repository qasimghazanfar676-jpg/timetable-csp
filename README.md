# Constraint-Based University Timetable Scheduler

CS272 Artificial Intelligence Semester Project
NUST SEECS | BSAI-2k25 | Fall 2026

## Overview

A university timetable scheduling system that models
class scheduling as a Constraint Satisfaction Problem
(CSP) and compares systematic and stochastic AI methods.

## Planned Algorithms

- Baseline Backtracking
- Minimum Remaining Values (MRV)
- Degree Heuristic
- Least Constraining Value (LCV)
- Forward Checking
- AC-3 Constraint Propagation
- Genetic Algorithm
- Hybrid Optimization (Stretch Goal)
- Timetable Repair (Stretch Goal)

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Testing

```powershell
python -m pytest
```

## Benchmarking

Planned benchmark command (available after implementation):

```powershell
python -m ttsched.bench --quick
```

## Evaluation

- Execution time
- Nodes expanded
- Backtracks
- Maximum recursion depth
- Peak domain entries
- Hard constraint violations
- Soft constraint penalty
- Success rate

## Results

Pending implementation and experimental evaluation.

## AI Usage

Generative AI assistance is documented in docs/AI_USAGE.md.