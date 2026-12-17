"""Reproducible feasible bottleneck: one room, six sessions, one forced slot."""
import csv
from pathlib import Path

from ttsched.constraints import hard_violations
from ttsched.csp_solver import solve
from ttsched.model import Instance, Room, Session


def make_bottleneck():
    slots = list(range(6))
    sessions = [
        Session(
            id=f"S{i}", course=f"Course {i}", group=f"G{i}",
            instructor=f"I{i}", sections=(f"G{i}",), size=20
        )
        for i in range(6)
    ]
    return Instance(
        name="Single-room forced-period bottleneck",
        days=1, slots=slots, rooms=[Room("R1", 30, "lecture")],
        sessions=sessions,
        instructor_unavailable={"I5": {(0, slot) for slot in slots[1:]}},
        synthetic=True
    )


def main():
    inst = make_bottleneck()
    rows = []
    for name, options in [
        ("baseline", {}),
        ("mrv+degree+lcv+fc", {"mrv": True, "degree": True, "lcv": True, "fc": True}),
    ]:
        assignment, stats = solve(inst, time_limit=3, **options)
        valid = (
            assignment is not None
            and len(assignment) == len(inst.sessions)
            and not hard_violations(inst, assignment)
        )
        row = {
            "instance": inst.name, "method": name, "success": valid,
            **{k: stats[k] for k in (
                "status", "time_s", "nodes", "backtracks", "max_depth", "peak_domain_entries"
            )}
        }
        rows.append(row)
        print(row)
    out = Path("results/bottleneck_comparison.csv")
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return rows


if __name__ == "__main__":
    main()
