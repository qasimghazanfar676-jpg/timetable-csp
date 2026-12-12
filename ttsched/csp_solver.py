import sys
import time
from collections import Counter

from ttsched.constraints import (
    is_consistent,
    pair_violations,
    unary_violations
)


class SearchTimeout(Exception):
    pass


def _search(
    inst,
    mrv=False,
    degree=False,
    lcv=False,
    time_limit=None,
    count_all=False
):
    start_time = time.perf_counter()

    assignment = {}
    solution = None
    solution_count = 0

    stats = {
        "status": "no_solution",
        "time_s": 0.0,
        "nodes": 0,
        "backtracks": 0,
        "max_depth": 0,
        "peak_domain_entries": 0
    }

    sessions = inst.sessions

    values = [
        (day, slot, room.id)
        for day in range(inst.days)
        for slot in sorted(inst.slots)
        for room in sorted(inst.rooms, key=lambda r: r.id)
    ]

    neighbours = {
        session.id: [
            other
            for other in sessions
            if other.id != session.id
            and (
                session.instructor == other.instructor
                or set(session.sections) & set(other.sections)
            )
        ]
        for session in sessions
    } if degree or lcv else {}

    active_entries = len(values)
    stats["peak_domain_entries"] = active_entries

    def check_timeout():
        if (
            time_limit is not None
            and time.perf_counter() - start_time >= time_limit
        ):
            raise SearchTimeout()

    def record_peak(extra=0):
        stats["peak_domain_entries"] = max(
            stats["peak_domain_entries"],
            active_entries + extra
        )

    def legal_values(session):
        legal = []

        for value in values:
            check_timeout()

            if is_consistent(
                inst, assignment, session.id, value
            ):
                legal.append(value)

        return legal

    def remaining_degree(session):
        return sum(
            other.id not in assignment
            for other in neighbours[session.id]
        )

    def select_session():

        unassigned = [
            session for session in sessions
            if session.id not in assignment
        ]

        if not (mrv or degree or lcv):
            return unassigned[0], values

        domains = {}
        domain_entries = 0

        if mrv or lcv:

            for session in unassigned:

                domain = legal_values(session)

                domains[session.id] = domain
                domain_entries += len(domain)

                record_peak(domain_entries)

        if mrv:

            selected = min(
                unassigned,
                key=lambda s: (
                    len(domains[s.id]),
                    -remaining_degree(s) if degree else 0,
                    s.id
                )
            )

        elif degree:

            selected = min(
                unassigned,
                key=lambda s: (
                    -remaining_degree(s),
                    s.id
                )
            )

        else:
            selected = unassigned[0]

        selected_values = domains.get(
            selected.id, values
        )

        if lcv:

            remaining_neighbours = [
                other
                for other in neighbours[selected.id]
                if other.id not in assignment
            ]

            def lcv_score(value):

                eliminated = 0

                for other in remaining_neighbours:

                    for other_value in domains[other.id]:

                        check_timeout()

                        if pair_violations(
                            selected,
                            value,
                            other,
                            other_value
                        ):
                            eliminated += 1

                return eliminated, value

            selected_values.sort(key=lcv_score)

        return selected, selected_values

    def backtrack():

        nonlocal solution
        nonlocal solution_count
        nonlocal active_entries

        check_timeout()

        stats["max_depth"] = max(
            stats["max_depth"],
            len(assignment)
        )

        if len(assignment) == len(sessions):

            solution_count += 1

            if solution is None:
                solution = assignment.copy()

            return True

        session, ordered_values = select_session()

        stored_entries = (
            len(ordered_values)
            if ordered_values is not values
            else 0
        )

        active_entries += stored_entries
        record_peak()

        found_solution = False

        try:

            for value in ordered_values:

                check_timeout()

                stats["nodes"] += 1

                if not is_consistent(
                    inst, assignment, session.id, value
                ):
                    continue

                assignment[session.id] = value

                try:
                    found = backtrack()

                finally:
                    del assignment[session.id]

                if found:

                    found_solution = True

                    if not count_all:
                        return True

                else:
                    stats["backtracks"] += 1

            return found_solution

        finally:

            active_entries -= stored_entries

    original_limit = sys.getrecursionlimit()

    try:

        required_limit = len(sessions) + 200

        if required_limit > original_limit:
            sys.setrecursionlimit(required_limit)

        found = backtrack()

        stats["status"] = (
            "solved" if found else "no_solution"
        )

    except SearchTimeout:

        stats["status"] = "timeout"
        solution = None

    finally:

        sys.setrecursionlimit(original_limit)

        stats["time_s"] = (
            time.perf_counter() - start_time
        )

    return solution, stats, solution_count


def _search_fc(
    inst,
    mrv=False,
    degree=False,
    lcv=False,
    time_limit=None,
    count_all=False
):
    start_time = time.perf_counter()

    assignment = {}
    solution = None
    solution_count = 0
    sessions = inst.sessions

    stats = {
        "status": "no_solution",
        "time_s": 0.0,
        "nodes": 0,
        "backtracks": 0,
        "max_depth": 0,
        "peak_domain_entries": 0
    }

    domains = {
        session.id: set()
        for session in sessions
    }

    section_sets = {
        session.id: set(session.sections)
        for session in sessions
    }

    neighbours = {
        session.id: {
            other.id
            for other in sessions
            if other.id != session.id
            and (
                session.instructor == other.instructor
                or section_sets[session.id]
                & section_sets[other.id]
            )
        }
        for session in sessions
    }

    trail = []

    stored_entries = 0
    snapshot_entries = 0

    def check_timeout():
        if (
            time_limit is not None
            and time.perf_counter() - start_time >= time_limit
        ):
            raise SearchTimeout()

    def record_peak(extra=0):
        stats["peak_domain_entries"] = max(
            stats["peak_domain_entries"],
            stored_entries + snapshot_entries + extra
        )

    def initialize_domains():

        nonlocal stored_entries

        for session in sessions:

            for day in range(inst.days):

                for slot in sorted(inst.slots):

                    for room in sorted(
                        inst.rooms,
                        key=lambda r: r.id
                    ):

                        check_timeout()

                        value = (day, slot, room.id)

                        if not unary_violations(
                            inst, session, value
                        ):

                            domains[session.id].add(value)

                            stored_entries += 1

                            record_peak()

    def remaining_degree(session):

        return sum(
            other_id not in assignment
            for other_id in neighbours[session.id]
        )

    def select_session():

        unassigned = [
            session
            for session in sessions
            if session.id not in assignment
        ]

        if mrv:

            return min(
                unassigned,
                key=lambda s: (
                    len(domains[s.id]),
                    -remaining_degree(s) if degree else 0,
                    s.id
                )
            )

        if degree:

            return min(
                unassigned,
                key=lambda s: (
                    -remaining_degree(s),
                    s.id
                )
            )

        return unassigned[0]

    def order_values(session):

        values = sorted(domains[session.id])

        record_peak(len(values))

        if not lcv:
            return values

        neighbour_counts = []

        for other in sessions:

            check_timeout()

            if (
                other.id in assignment
                or other.id not in neighbours[session.id]
            ):
                continue

            counts = Counter(
                (day, slot)
                for day, slot, room in domains[other.id]
            )

            neighbour_counts.append(
                (other.duration, counts)
            )

        def lcv_score(value):

            check_timeout()

            day, start, room = value
            eliminated = 0

            for duration, counts in neighbour_counts:

                for slot in range(
                    start - duration + 1,
                    start + session.duration
                ):

                    eliminated += counts.get(
                        (day, slot), 0
                    )

            return eliminated, value

        values.sort(key=lcv_score)

        return values

    def forward_check(session, value):

        day, start, room = value
        end = start + session.duration

        for other in sessions:

            check_timeout()

            if other.id in assignment:
                continue

            shared_resource = (
                other.id in neighbours[session.id]
            )

            domain = domains[other.id]

            candidates = tuple(domain)

            record_peak(len(candidates))

            for candidate in candidates:

                check_timeout()

                other_day, other_start, other_room = (
                    candidate
                )

                other_end = (
                    other_start + other.duration
                )

                overlaps = (
                    day == other_day
                    and start < other_end
                    and other_start < end
                )

                if overlaps and (
                    shared_resource or room == other_room
                ):

                    domain.remove(candidate)

                    trail.append(
                        (other.id, candidate)
                    )

            del candidates

            if not domain:
                return False

        return True

    def restore(marker):

        while len(trail) > marker:

            session_id, value = trail.pop()

            domains[session_id].add(value)

    def backtrack():

        nonlocal solution
        nonlocal solution_count
        nonlocal snapshot_entries

        check_timeout()

        stats["max_depth"] = max(
            stats["max_depth"],
            len(assignment)
        )

        if len(assignment) == len(sessions):

            solution_count += 1

            if solution is None:
                solution = assignment.copy()

            return True

        session = select_session()

        values = order_values(session)

        snapshot_entries += len(values)
        record_peak()

        found_solution = False

        try:

            for value in values:

                check_timeout()

                stats["nodes"] += 1

                marker = len(trail)

                assignment[session.id] = value

                stats["max_depth"] = max(
                    stats["max_depth"],
                    len(assignment)
                )

                try:

                    if forward_check(session, value):

                        found = backtrack()

                    else:

                        found = False

                finally:

                    restore(marker)

                    del assignment[session.id]

                if found:

                    found_solution = True

                    if not count_all:
                        return True

                else:

                    stats["backtracks"] += 1

            return found_solution

        finally:

            snapshot_entries -= len(values)

    original_limit = sys.getrecursionlimit()

    try:

        required_limit = len(sessions) + 200

        if required_limit > original_limit:
            sys.setrecursionlimit(required_limit)

        initialize_domains()

        if any(
            not domain for domain in domains.values()
        ):

            stats["status"] = "no_solution"

        else:

            found = backtrack()

            stats["status"] = (
                "solved" if found else "no_solution"
            )

    except SearchTimeout:

        stats["status"] = "timeout"
        solution = None

    finally:

        sys.setrecursionlimit(original_limit)

        stats["time_s"] = (
            time.perf_counter() - start_time
        )

    return solution, stats, solution_count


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

    if ac3 != "off":
        raise NotImplementedError(
            "AC-3 will be implemented in T9."
        )

    search = _search_fc if fc else _search

    assignment, stats, _ = search(
        inst,
        mrv=mrv,
        degree=degree,
        lcv=lcv,
        time_limit=time_limit
    )

    return assignment, stats


def count_solutions(
    inst,
    mrv=False,
    degree=False,
    lcv=False,
    fc=False
):

    search = _search_fc if fc else _search

    _, _, count = search(
        inst,
        mrv=mrv,
        degree=degree,
        lcv=lcv,
        count_all=True
    )

    return count