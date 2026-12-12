import time
import sys

from ttsched.constraints import is_consistent


def solve(
    inst,
    mrv=False,
    degree=False,
    lcv=False,
    fc=False,
    ac3="off",
    time_limit=None,
    seed=None
):
    if mrv or degree or lcv or fc or ac3 != "off":
        raise NotImplementedError(
            "Improved CSP features will be implemented in T7-T9."
        )

    start_time = time.perf_counter()

    assignment = {}

    stats = {
        "status": "no_solution",
        "time_s": 0.0,
        "nodes": 0,
        "backtracks": 0,
        "max_depth": 0,
        "peak_domain_entries": 0
    }

    sessions = inst.sessions

    # Fixed value ordering: day, slot, room.
    values = [
        (day, slot, room.id)
        for day in range(inst.days)
        for slot in sorted(inst.slots)
        for room in sorted(inst.rooms, key=lambda r: r.id)
    ]

    stats["peak_domain_entries"] = len(values)

    def timed_out():
        return (
            time_limit is not None
            and time.perf_counter() - start_time >= time_limit
        )

    def backtrack(index):

        if timed_out():
            return "timeout"

        stats["max_depth"] = max(
            stats["max_depth"], index
        )

        # Every session has been assigned.
        if index == len(sessions):
            return "solved"

        session = sessions[index]

        for value in values:

            if timed_out():
                return "timeout"

            stats["nodes"] += 1

            if not is_consistent(
                inst, assignment, session.id, value
            ):
                continue

            assignment[session.id] = value

            result = backtrack(index + 1)

            if result == "solved":
                return "solved"

            del assignment[session.id]

            if result == "timeout":
                return "timeout"

            stats["backtracks"] += 1

        return "no_solution"

    # Allow recursion for larger timetable instances.
    original_limit = sys.getrecursionlimit()

    try:
        required_limit = len(sessions) + 200

        if required_limit > original_limit:
            sys.setrecursionlimit(required_limit)

        status = backtrack(0)

    finally:
        sys.setrecursionlimit(original_limit)

    stats["status"] = status
    stats["time_s"] = time.perf_counter() - start_time

    if status == "solved":
        return assignment, stats

    return None, stats