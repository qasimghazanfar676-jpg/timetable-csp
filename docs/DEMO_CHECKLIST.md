# SchedAI demo and submission checklist

## Verify before tagging

- Run `python -m pytest -q` from the project root.
- Run `python -m ttsched.repair_experiment` and
  `python -m ttsched.bottleneck_experiment`.
- Start Streamlit. Create two temporary demo accounts with distinct passwords.
- Account A: generate a real or custom timetable and save it. Load it, choose
  an instructor/classroom closure that overlaps a scheduled session, and
  verify that conflict detection shows at least one conflict.
- Run repair; verify zero remaining violations and compare changed sessions.
  Save the repaired schedule as a version. Confirm the original is preserved.
- Export JSON/CSV/report and download a backup.
- Sign out and sign into B: verify A's private schedules are not listed.
- Sign back into A: verify persistence. Stop/restart Streamlit and sign back in.
- Capture a short backup demo recording and screenshots. Use demo passwords only.

## Presentation narrative (about 5 minutes)

1. Formulate variables, domains, hard constraints and the weighted soft cost.
2. Show the real dataset and explain the partial-scope limitations.
3. Show the baseline and staged CSP improvement. On the tight bottleneck,
   compare 1,587 vs 6 nodes and 261 vs 0 backtracks.
4. Explain why GA has no completeness guarantee and hybrid preserves feasibility.
   Show the hybrid results and identify the comparison baseline.
5. Demonstrate a disruption and saving a repaired version. Explain the
   1.0 vs 39.1 average changed-session result.
6. Discuss impossible instances, timeouts, scaling, model vs real-world validity,
   and the logical memory-proxy limitation.

## Release and submission

- Review changes and test output before creating the feature PR.
- Merge the verified feature branch into main only after review.
- Tag the exact merged commit, keeping earlier tags.
- Include source code, requirements, README, datasets, recorded experiments,
  figures, final report, contribution statement, AI disclosure and backup demo.
- Confirm the instructor's required submission file format and rubric before upload.
