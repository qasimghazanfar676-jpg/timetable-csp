from itertools import combinations
from collections import defaultdict


DEFAULT_WEIGHTS = {
    "student_gaps": 3.0,
    "instructor_gaps": 2.0,
    "early_classes": 1.0,
    "late_classes": 1.0,
    "course_distribution": 2.0
}


def occupied_slots(session, value):
    day, start, room = value

    return {
        (day, slot)
        for slot in range(start, start + session.duration)
    }


def unary_violations(inst, session, value):
    violations = []

    day, start, room_id = value

    rooms = {
        room.id: room
        for room in inst.rooms
    }

    room = rooms.get(room_id)

    occupied = occupied_slots(session, value)

    if (
        not 0 <= day < inst.days
        or session.duration < 1
        or room is None
        or any(
            slot not in inst.slots
            for _, slot in occupied
        )
    ):
        violations.append("grid")

    if room is not None:

        if (
            room.capacity is not None
            and session.size is not None
            and session.size > room.capacity
        ):
            violations.append("capacity")

        if (
            room.kind != "unknown"
            and session.kind != "unknown"
            and room.kind != session.kind
        ):
            violations.append("kind")

    unavailable = inst.instructor_unavailable.get(
        session.instructor, set()
    )

    if occupied & unavailable:
        violations.append("unavailable")

    return violations


def pair_violations(
    first,
    first_value,
    second,
    second_value
):
    violations = []

    first_slots = occupied_slots(
        first, first_value
    )

    second_slots = occupied_slots(
        second, second_value
    )

    if not first_slots & second_slots:
        return violations

    if first.instructor == second.instructor:
        violations.append("instructor")

    if first_value[2] == second_value[2]:
        violations.append("room")

    if set(first.sections) & set(second.sections):
        violations.append("section")

    return violations


def hard_violations(inst, assignment):
    violations = []

    sessions = {
        session.id: session
        for session in inst.sessions
    }

    valid_ids = []

    for session_id, value in assignment.items():

        if session_id not in sessions:

            violations.append(
                ("grid", (session_id,))
            )

            continue

        session = sessions[session_id]

        valid_ids.append(session_id)

        for violation in unary_violations(
            inst, session, value
        ):

            violations.append(
                (violation, (session_id,))
            )

    for first_id, second_id in combinations(
        valid_ids, 2
    ):

        first = sessions[first_id]
        second = sessions[second_id]

        conflicts = pair_violations(
            first,
            assignment[first_id],
            second,
            assignment[second_id]
        )

        for violation in conflicts:

            violations.append(
                (violation, (first_id, second_id))
            )

    return violations


def is_consistent(
    inst,
    assignment,
    session_id,
    value
):

    sessions = {
        session.id: session
        for session in inst.sessions
    }

    if session_id not in sessions:
        return False

    session = sessions[session_id]

    if unary_violations(inst, session, value):
        return False

    for other_id, other_value in assignment.items():

        if other_id == session_id:
            continue

        if other_id not in sessions:
            return False

        conflicts = pair_violations(
            session,
            value,
            sessions[other_id],
            other_value
        )

        if conflicts:
            return False

    return True


def _count_gaps(schedule, valid_slots):

    total = 0

    for occupied in schedule.values():

        if len(occupied) < 2:
            continue

        first = min(occupied)
        last = max(occupied)

        total += sum(
            1
            for slot in valid_slots
            if first < slot < last
            and slot not in occupied
        )

    return total


def soft_penalty(inst, assignment, weights=None):

    active_weights = DEFAULT_WEIGHTS.copy()

    if weights is not None:

        unknown = set(weights) - set(active_weights)

        if unknown:

            raise ValueError(
                f"Unknown penalty weights: {sorted(unknown)}"
            )

        active_weights.update(weights)

    if any(
        weight < 0
        for weight in active_weights.values()
    ):

        raise ValueError(
            "Penalty weights cannot be negative."
        )

    breakdown = {
        key: 0
        for key in DEFAULT_WEIGHTS
    }

    sessions = {
        session.id: session
        for session in inst.sessions
    }

    student_schedule = defaultdict(set)
    instructor_schedule = defaultdict(set)
    course_days = defaultdict(int)

    valid_slots = sorted(set(inst.slots))

    if not valid_slots:
        return 0.0, breakdown

    valid_slot_set = set(valid_slots)

    first_slot = valid_slots[0]
    last_slot = valid_slots[-1]

    for session_id, value in assignment.items():

        if session_id not in sessions:
            continue

        session = sessions[session_id]

        day, start, room = value

        if not 0 <= day < inst.days:
            continue

        periods = {
            slot
            for slot in range(
                start,
                start + session.duration
            )
            if slot in valid_slot_set
        }

        if not periods:
            continue

        # Record occupied student periods.
        for section in session.sections:

            student_schedule[
                (section, day)
            ].update(periods)

        # Record occupied instructor periods.
        instructor_schedule[
            (session.instructor, day)
        ].update(periods)

        if start == first_slot:

            breakdown["early_classes"] += 1

        if last_slot in periods:

            breakdown["late_classes"] += 1

        # Count sessions of the same course group per day.
        course_key = (
            session.course,
            session.group,
            tuple(sorted(session.sections)),
            day
        )

        course_days[course_key] += 1

    breakdown["student_gaps"] = _count_gaps(
        student_schedule,
        valid_slots
    )

    breakdown["instructor_gaps"] = _count_gaps(
        instructor_schedule,
        valid_slots
    )

    breakdown["course_distribution"] = sum(
        max(0, count - 1)
        for count in course_days.values()
    )

    total = sum(
        breakdown[key] * active_weights[key]
        for key in breakdown
    )

    return float(total), breakdown