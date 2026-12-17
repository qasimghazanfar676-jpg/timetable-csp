# Generative AI Usage Log

This document records generative AI assistance received
during the development of the CS272 semester project.

| Task | AI Assistance | Student Implementation and Verification |
|---|---|---|
| T1 | Provided environment setup commands, project structure, dependency guidance and documentation templates. | Executed setup commands, configured VS Code, installed dependencies and created the project structure. |
| T2 | Provided data model implementation, JSON serialization, real timetable extraction, dataset modelling decisions, schema documentation and automated tests. | Implemented the files in VS Code, approved the modelling approach, verified dataset loading and executed all five tests successfully. |
| T3 | Provided hard constraint checker, incremental consistency checker and automated tests. | Implemented the code, verified all 17 tests and validated the 41-session real timetable against the modelled constraints. |
| T4 | Provided baseline backtracking solver, timeout handling, performance statistics and automated tests. | Implemented the solver in VS Code, verified all 25 tests and successfully solved a temporary 30-session synthetic instance. |
| T5 | Provided seeded synthetic instance generator, planted timetable generation, configurable tightness, impossible instance generation and automated tests. | Implemented the generator, verified all 43 tests and confirmed zero hard violations in all four planted timetables. |
| T6 | Provided automated benchmarking harness, CSV generation, statistical summaries, timeout reporting and benchmark tests. | Implemented the harness, executed benchmarks and verified deterministic node counts and timeout reporting. |
| T7 | Provided MRV, Degree Heuristic, LCV, solution counting, ablation benchmarking and automated tests. | Implemented the heuristics, verified all 66 tests and evaluated 16 benchmark runs. |
| T8 | Provided Forward Checking, incremental domain maintenance, trail restoration, optimized LCV scoring and automated tests. | Implemented the code, verified all 86 tests and evaluated 20 benchmark runs across five configurations. |
| T9 | Provided AC-3 preprocessing, MAC, optimized arc revision, propagation statistics, benchmark integration and automated tests. | Implemented both AC-3 modes, resolved the benchmark import issue, verified all 101 tests and executed 35 benchmark runs. |
| T10 | Provided weighted soft constraint scoring, configurable penalty weights and automated tests. | Implemented the scoring system, verified all 117 tests and calculated the real timetable reference penalty of 27.0. |
| T11 | Provided Genetic Algorithm implementation, optimized fitness evaluation, tournament selection, crossover, mutation, elitism, convergence tracking and automated tests. | Implemented the algorithm, verified all 133 tests and executed five seeded experiments with a 100% success rate. |
| T12 | Provided unified benchmarking infrastructure, statistical analysis, automated plotting, comparative evaluation and benchmark tests. | Implemented the modules, verified all 145 tests, executed 240 benchmark runs, generated 10 performance graphs and reviewed experimental findings. |
| T13 | Provided Streamlit dashboard, timetable visualization, custom dataset management, JSON/Excel/CSV importing, configurable soft constraint weights, export functionality and automated tests. | Implemented the interface, verified custom timetable generation and weighted penalty calculations, and passed all 193 automated tests. |
| T14 | Provided hybrid CSP-GA optimization, feasibility-preserving evolutionary operators, dashboard integration, comparative benchmarking, performance plots and automated tests. | Implemented the hybrid algorithm, verified all 211 tests, completed 30 benchmark runs and verified hybrid optimization through the browser interface. |
| T15 | Assisted implementation of disruption-aware repair, versioned SQLite persistence, login/registration, account isolation and tests. | User supplied a Windows result of 275 passing tests, including repair, storage and authentication suites. |
| Finalization audit | Independently inspected the supplied source archive, reran the real-data repair experiment, added a paired fresh-CSP baseline and restriction-aware reports, designed a reproducible feasible bottleneck experiment, added regression tests, and updated documentation. | Results were independently checked in the audit environment; the student must run the updated suite and review/merge the release on their own Git branch. |
