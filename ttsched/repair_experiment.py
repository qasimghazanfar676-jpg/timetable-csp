import csv
import json

from pathlib import Path

from ttsched.model import load_instance

from ttsched.repair import (
    repair_timetable,
    repair_violations,
    restriction_violations,
    changed_sessions
)

from ttsched.csp_solver import solve
from ttsched.constraints import soft_penalty


def main():

    inst = load_instance(
        "data/real_instance.json"
    )

    with open(
        "data/real_assignment.json",
        encoding="utf-8"
    ) as file:

        original = {
            sid: tuple(value)
            for sid, value in json.load(file).items()
        }

    sessions = {
        session.id: session
        for session in inst.sessions
    }

    seeds = [42, 43, 44, 45, 46]

    selected_ids = sorted(original)[:5]

    rows = []

    for index, sid in enumerate(selected_ids):

        seed = seeds[index]

        session = sessions[sid]

        day, slot, room = original[sid]

        scenarios = [
            (
                "Instructor unavailable",
                [{
                    "type": "instructor_unavailable",
                    "instructor": session.instructor,
                    "day": day,
                    "slot": slot
                }]
            ),
            (
                "Classroom unavailable",
                [{
                    "type": "room_unavailable",
                    "room": room,
                    "day": day,
                    "slot": slot
                }]
            )
        ]

        for scenario, restrictions in scenarios:

            initial_conflicts = repair_violations(inst, original, restrictions)
            assert initial_conflicts, "The selected disruption must invalidate the original timetable."

            repaired, stats = repair_timetable(
                inst,
                original,
                restrictions=restrictions,
                seed=seed,
                time_limit=3,
                max_extra_moves=3
            )

            if repaired is not None:

                assert not repair_violations(
                    inst,
                    repaired,
                    restrictions
                )

            # Same instance, restrictions and budget, with no original
            # schedule supplied to the scratch CSP solver.
            scratch, scratch_stats = solve(
                inst,
                mrv=True, degree=True, lcv=True, fc=True,
                seed=seed, time_limit=3,
                value_filter=lambda session, value: not restriction_violations(
                    session, value, restrictions
                )
            )
            scratch_valid = (
                scratch is not None
                and not repair_violations(inst, scratch, restrictions)
            )
            if scratch is not None:
                assert scratch_valid, "Scratch solver returned an invalid timetable."

            row = {
                "instance": inst.name,
                "scenario": scenario,
                "target_session": sid,
                "seed": seed,
                "initial_conflicts": len(initial_conflicts),
                "success": stats["success"],
                "timed_out": stats["timed_out"],
                "phase": stats["phase"],
                "affected_sessions": len(
                    stats["affected_sessions"]
                ),
                "changed_sessions": stats[
                    "changed_count"
                ],
                "unchanged_sessions": stats.get(
                    "unchanged_count"
                ),
                "initial_soft_penalty": stats[
                    "initial_soft_penalty"
                ],
                "final_soft_penalty": stats[
                    "soft_penalty"
                ],
                "time_s": stats["time_s"],
                "nodes": stats["nodes"],
                "backtracks": stats["backtracks"],
                "scratch_success": scratch_valid,
                "scratch_status": scratch_stats["status"],
                "scratch_changed_sessions": (
                    len(changed_sessions(original, scratch)) if scratch_valid else None
                ),
                "scratch_soft_penalty": (
                    soft_penalty(inst, scratch)[0] if scratch_valid else None
                ),
                "scratch_time_s": scratch_stats["time_s"],
                "scratch_nodes": scratch_stats["nodes"],
                "scratch_backtracks": scratch_stats["backtracks"]
            }

            rows.append(row)

            print(
                f"{scenario} | "
                f"Session={sid} | "
                f"Success={row['success']} | "
                f"Changed={row['changed_sessions']} | "
                f"Time={row['time_s']:.4f}s"
            )

    output = Path(
        "results/t15_repair_results.csv"
    )

    output.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with output.open(
        "w",
        encoding="utf-8",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(rows[0])
        )

        writer.writeheader()

        writer.writerows(rows)

    successful = [
        row
        for row in rows
        if row["success"]
    ]

    print("\nREPAIR BENCHMARK SUMMARY")
    print("=" * 60)

    print("Total experiments:", len(rows))

    print("Successful repairs:", len(successful))

    print(
        "Success rate:",
        len(successful) / len(rows) * 100
    )

    if successful:

        mean_changes = sum(
            row["changed_sessions"]
            for row in successful
        ) / len(successful)

        print(
            "Mean changed sessions:",
            mean_changes
        )

        print(
            "Mean preserved sessions:",
            len(inst.sessions) - mean_changes
        )

    scratch_successful = [row for row in rows if row["scratch_success"]]
    print("Scratch solves successful:", len(scratch_successful), "/", len(rows))
    if scratch_successful:
        mean_scratch = sum(row["scratch_changed_sessions"] for row in scratch_successful) / len(scratch_successful)
        print("Mean changed sessions (scratch):", mean_scratch)
    print("Results saved:", output)


if __name__ == "__main__":
    main()