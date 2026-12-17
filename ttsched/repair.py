import random
import time

from itertools import combinations

from ttsched.constraints import (
    unary_violations,
    pair_violations,
    hard_violations,
    soft_penalty
)

from ttsched.preferences import normalize_weights


class RepairTimeout(Exception):
    pass


def validate_restrictions(inst, restrictions):

    sessions = {
        session.id: session
        for session in inst.sessions
    }

    rooms = {
        room.id
        for room in inst.rooms
    }

    instructors = {
        session.instructor
        for session in inst.sessions
    }

    for restriction in restrictions:

        kind = restriction.get("type")

        if kind not in {
            "instructor_unavailable",
            "room_unavailable",
            "reschedule_session"
        }:

            raise ValueError(
                f"Unknown restriction: {kind}"
            )

        day = restriction.get("day")
        slot = restriction.get("slot")

        if type(day) is not int or not 0 <= day < inst.days:
            raise ValueError("Invalid restriction day.")

        if type(slot) is not int or slot not in inst.slots:
            raise ValueError("Invalid restriction slot.")

        if kind == "instructor_unavailable":

            if restriction.get("instructor") not in instructors:
                raise ValueError("Unknown instructor.")

        elif kind == "room_unavailable":

            if restriction.get("room") not in rooms:
                raise ValueError("Unknown room.")

        else:

            sid = restriction.get("session_id")

            if sid not in sessions:
                raise ValueError("Unknown session.")

            room = restriction.get("room")

            if room is not None and room not in rooms:
                raise ValueError("Unknown requested room.")


def restriction_violations(
    session,
    value,
    restrictions
):

    day, start, room = value

    occupied = range(
        start,
        start + session.duration
    )

    violations = []

    for restriction in restrictions:

        kind = restriction["type"]

        restricted_day = restriction["day"]

        restricted_slot = restriction["slot"]

        overlaps = (
            day == restricted_day
            and restricted_slot in occupied
        )

        if kind == "instructor_unavailable":

            if (
                session.instructor
                == restriction["instructor"]
                and overlaps
            ):

                violations.append(
                    "instructor_unavailable"
                )

        elif kind == "room_unavailable":

            if (
                room == restriction["room"]
                and overlaps
            ):

                violations.append(
                    "room_unavailable"
                )

        elif kind == "reschedule_session":

            if session.id != restriction["session_id"]:
                continue

            requested_room = restriction.get("room")

            if (
                day != restricted_day
                or start != restricted_slot
                or (
                    requested_room is not None
                    and room != requested_room
                )
            ):

                violations.append(
                    "reschedule_session"
                )

    return violations


def repair_violations(
    inst,
    assignment,
    restrictions
):

    violations = list(
        hard_violations(inst, assignment)
    )

    for session in inst.sessions:

        if session.id not in assignment:

            violations.append(
                ("missing_session", (session.id,))
            )

            continue

        for violation in restriction_violations(
            session,
            assignment[session.id],
            restrictions
        ):

            violations.append(
                (violation, (session.id,))
            )

    return violations


def changed_sessions(original, repaired):

    return sorted(
        sid
        for sid in set(original) | set(repaired)
        if original.get(sid) != repaired.get(sid)
    )


def repair_timetable(
    inst,
    original,
    restrictions=None,
    weights=None,
    seed=42,
    time_limit=5.0,
    max_extra_moves=3
):

    if time_limit is not None and time_limit < 0:
        raise ValueError("Invalid time limit.")

    if max_extra_moves < 0:
        raise ValueError("Invalid repair move limit.")

    restrictions = [
        dict(item)
        for item in (restrictions or [])
    ]

    validate_restrictions(inst, restrictions)

    weights = normalize_weights(weights)

    start_time = time.perf_counter()

    rng = random.Random(seed)

    sessions = {
        session.id: session
        for session in inst.sessions
    }

    ids = sorted(sessions)

    # Normalize JSON lists to assignment tuples.

    original = {
        sid: tuple(value)
        for sid, value in original.items()
        if sid in sessions
    }

    original_soft, _ = soft_penalty(
        inst,
        original,
        weights=weights
    )

    initial_violations = repair_violations(
        inst,
        original,
        restrictions
    )

    affected = {
        sid
        for _, members in initial_violations
        for sid in members
        if sid in sessions
    }

    best = None
    best_score = None

    nodes = 0
    backtracks = 0

    timed_out = False

    domains = {}

    phase = "no_changes_required"

    def check_timeout():

        if (
            time_limit is not None
            and time.perf_counter() - start_time
            >= time_limit
        ):

            raise RepairTimeout()

    def legal_value(sid, value):

        return (
            not unary_violations(
                inst,
                sessions[sid],
                value
            )
            and not restriction_violations(
                sessions[sid],
                value,
                restrictions
            )
        )

    def get_domain(sid):

        if sid in domains:
            return domains[sid]

        legal = []

        for day in range(inst.days):

            for slot in sorted(inst.slots):

                for room in inst.rooms:

                    check_timeout()

                    value = (
                        day,
                        slot,
                        room.id
                    )

                    if legal_value(sid, value):
                        legal.append(value)

        rng.shuffle(legal)

        previous = original.get(sid)

        def distance(value):

            if previous is None:
                return (1, 1, 1, 1)

            return (
                value != previous,
                value[0] != previous[0],
                abs(value[1] - previous[1]),
                value[2] != previous[2]
            )

        legal.sort(key=distance)

        domains[sid] = legal

        return legal

    def compatible(sid, value, assignment):

        for other, other_value in assignment.items():

            if pair_violations(
                sessions[sid],
                value,
                sessions[other],
                other_value
            ):

                return False

        return True

    def consider(assignment):

        nonlocal best
        nonlocal best_score

        changes = len(
            changed_sessions(
                original,
                assignment
            )
        )

        penalty, _ = soft_penalty(
            inst,
            assignment,
            weights=weights
        )

        score = (
            changes,
            penalty
        )

        if best_score is None or score < best_score:

            best = dict(assignment)

            best_score = score

    def search(assignment, remaining, moves, limit):

        nonlocal nodes
        nonlocal backtracks

        check_timeout()

        if moves > limit:
            return

        if (
            best_score is not None
            and moves > best_score[0]
        ):

            return

        if not remaining:

            consider(assignment)

            return

        # MRV: select the session with
        # the fewest currently legal values.

        selected = None

        selected_values = None

        for sid in remaining:

            check_timeout()

            candidates = []

            for value in get_domain(sid):

                check_timeout()

                change = int(
                    original.get(sid) != value
                )

                if moves + change > limit:
                    continue

                if (
                    best_score is not None
                    and moves + change > best_score[0]
                ):

                    continue

                if compatible(
                    sid,
                    value,
                    assignment
                ):

                    candidates.append(value)

            if not candidates:

                backtracks += 1

                return

            if (
                selected_values is None
                or len(candidates) < len(selected_values)
            ):

                selected = sid

                selected_values = candidates

            if len(candidates) == 1:
                break

        next_remaining = [
            sid
            for sid in remaining
            if sid != selected
        ]

        for value in selected_values:

            check_timeout()

            change = int(
                original.get(selected) != value
            )

            nodes += 1

            assignment[selected] = value

            try:

                search(
                    assignment,
                    next_remaining,
                    moves + change,
                    limit
                )

            finally:

                assignment.pop(
                    selected,
                    None
                )

    if not initial_violations:

        consider(original)

    else:

        try:

            # Phase 1: freeze unaffected sessions.

            phase = "local_repair"

            fixed = {
                sid: value
                for sid, value in original.items()
                if sid not in affected
            }

            remaining = sorted(affected)

            search(
                fixed.copy(),
                remaining,
                moves=0,
                limit=len(affected)
            )

            # Phase 2: allow other sessions to move
            # when local repair cannot find a solution.

            if best is None:

                phase = "extended_repair"

                search(
                    {},
                    ids,
                    moves=0,
                    limit=min(
                        len(ids),
                        len(affected) + max_extra_moves
                    )
                )

        except RepairTimeout:

            timed_out = True

    if best is None:

        return None, {
            "status": (
                "timeout"
                if timed_out
                else "repair_not_found"
            ),
            "success": False,
            "timed_out": timed_out,
            "phase": phase,
            "time_s": time.perf_counter() - start_time,
            "initial_violations": initial_violations,
            "affected_sessions": sorted(affected),
            "changed_sessions": [],
            "changed_count": None,
            "initial_soft_penalty": original_soft,
            "soft_penalty": None,
            "nodes": nodes,
            "backtracks": backtracks,
            "restrictions": restrictions,
            "weights": weights
        }

    final_violations = repair_violations(
        inst,
        best,
        restrictions
    )

    if final_violations or set(best) != set(ids):

        raise RuntimeError(
            "Repair produced an invalid timetable."
        )

    changed = changed_sessions(
        original,
        best
    )

    final_soft, breakdown = soft_penalty(
        inst,
        best,
        weights=weights
    )

    return best, {
        "status": "repaired",
        "success": True,
        "timed_out": timed_out,
        "phase": phase,
        "time_s": time.perf_counter() - start_time,
        "initial_violations": initial_violations,
        "affected_sessions": sorted(affected),
        "changed_sessions": changed,
        "changed_count": len(changed),
        "unchanged_count": len(ids) - len(changed),
        "initial_soft_penalty": original_soft,
        "soft_penalty": final_soft,
        "soft_breakdown": breakdown,
        "hard_violations": 0,
        "nodes": nodes,
        "backtracks": backtracks,
        "restrictions": restrictions,
        "weights": weights
    }