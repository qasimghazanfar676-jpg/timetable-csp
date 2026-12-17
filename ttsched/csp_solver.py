import sys
import time
from collections import Counter, deque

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
    count_all=False,
    value_filter=None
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

            if (value_filter is None or value_filter(session, value)) and is_consistent(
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

                if (value_filter is not None and not value_filter(session, value)) or not is_consistent(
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
    ac3="off",
    time_limit=None,
    count_all=False,
    value_filter=None
):
    start_time = time.perf_counter()

    assignment = {}
    solution = None
    solution_count = 0

    sessions = inst.sessions

    session_map = {
        session.id: session
        for session in sessions
    }

    stats = {
        "status": "no_solution",
        "time_s": 0.0,
        "nodes": 0,
        "backtracks": 0,
        "max_depth": 0,
        "peak_domain_entries": 0
    }

    if ac3 != "off":
        stats.update({
            "arcs_checked": 0,
            "arcs_revised": 0,
            "values_pruned_ac3": 0,
            "preprocessing_failed": False
        })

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
                        ) and (value_filter is None or value_filter(session, value)):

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

    def remove_value(session_id, value):

        domains[session_id].remove(value)

        trail.append(
            (session_id, value)
        )

    def restore(marker):

        while len(trail) > marker:

            session_id, value = trail.pop()

            domains[session_id].add(value)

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

                    remove_value(
                        other.id, candidate
                    )

            del candidates

            if not domain:
                return False

        return True

    def revise(first_id, second_id):

        # Remove values of the first variable that
        # have no supporting value in the second.

        stats["arcs_checked"] += 1

        first = session_map[first_id]
        second = session_map[second_id]

        first_domain = domains[first_id]
        second_domain = domains[second_id]

        # Summarize the second domain by day and
        # earliest/latest possible starting period.

        bounds = {}

        for day, start, room in second_domain:

            check_timeout()

            if day not in bounds:

                bounds[day] = (start, start)

            else:

                earliest, latest = bounds[day]

                bounds[day] = (
                    min(earliest, start),
                    max(latest, start)
                )

            # A different day always provides support.
            if len(bounds) > 1:
                return False

        revised = False

        candidates = tuple(first_domain)

        record_peak(len(candidates))

        for value in candidates:

            check_timeout()

            day, start, room = value

            supported = False

            if bounds:

                other_day = next(iter(bounds))

                earliest, latest = bounds[other_day]

                supported = (
                    day != other_day
                    or start + first.duration <= latest
                    or earliest + second.duration <= start
                )

            if not supported:

                remove_value(first_id, value)

                stats["values_pruned_ac3"] += 1

                revised = True

        if revised:
            stats["arcs_revised"] += 1

        return revised

    def enforce_ac3():

        check_timeout()

        unassigned = {
            session.id
            for session in sessions
            if session.id not in assignment
        }

        if any(
            not domains[sid]
            for sid in unassigned
        ):
            return False

        arcs = [
            (first_id, second_id)
            for first_id in sorted(unassigned)
            for second_id in sorted(
                neighbours[first_id]
            )
            if second_id in unassigned
        ]

        queue = deque(arcs)
        queued = set(arcs)

        while queue:

            check_timeout()

            first_id, second_id = queue.popleft()

            queued.remove(
                (first_id, second_id)
            )

            if revise(first_id, second_id):

                if not domains[first_id]:
                    return False

                # Reconsider arcs affected by pruning.

                for other_id in sorted(
                    neighbours[first_id]
                ):

                    if (
                        other_id == second_id
                        or other_id not in unassigned
                    ):
                        continue

                    arc = (other_id, first_id)

                    if arc not in queued:

                        queue.append(arc)
                        queued.add(arc)

        return True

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

                    consistent = forward_check(
                        session, value
                    )

                    if consistent and ac3 == "mac":

                        consistent = enforce_ac3()

                    if consistent:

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

        consistent = not any(
            not domain for domain in domains.values()
        )

        if consistent and ac3 in {"pre", "mac"}:

            consistent = enforce_ac3()

        if not consistent:

            stats["status"] = "no_solution"

            if ac3 != "off":
                stats["preprocessing_failed"] = True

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
    seed=None,
    value_filter=None
):

    if ac3 not in {"off", "pre", "mac"}:

        raise ValueError(
            "AC-3 must be off, pre or mac."
        )

    if fc or ac3 != "off":

        assignment, stats, _ = _search_fc(
            inst,
            mrv=mrv,
            degree=degree,
            lcv=lcv,
            ac3=ac3,
            time_limit=time_limit,
            value_filter=value_filter
        )

    else:

        assignment, stats, _ = _search(
            inst,
            mrv=mrv,
            degree=degree,
            lcv=lcv,
            time_limit=time_limit,
            value_filter=value_filter
        )

    return assignment, stats


def count_solutions(
    inst,
    mrv=False,
    degree=False,
    lcv=False,
    fc=False,
    ac3="off"
):

    if ac3 not in {"off", "pre", "mac"}:

        raise ValueError(
            "AC-3 must be off, pre or mac."
        )

    if fc or ac3 != "off":

        _, _, count = _search_fc(
            inst,
            mrv=mrv,
            degree=degree,
            lcv=lcv,
            ac3=ac3,
            count_all=True
        )

    else:

        _, _, count = _search(
            inst,
            mrv=mrv,
            degree=degree,
            lcv=lcv,
            count_all=True
        )

    return count