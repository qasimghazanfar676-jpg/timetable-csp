from itertools import combinations


def occupied_slots(session, value):
    day, start, room = value

    return {
        (day, slot)
        for slot in range(start, start + session.duration)
    }


def unary_violations(inst, session, value):
    violations = []
    day, start, room_id = value

    rooms = {room.id: room for room in inst.rooms}
    room = rooms.get(room_id)

    occupied = occupied_slots(session, value)

    # Validate the scheduling grid.
    if (
        not 0 <= day < inst.days
        or session.duration < 1
        or room is None
        or any(slot not in inst.slots for _, slot in occupied)
    ):
        violations.append("grid")

    if room is not None:

        # Check room capacity when data is available.
        if (
            room.capacity is not None
            and session.size is not None
            and session.size > room.capacity
        ):
            violations.append("capacity")

        # Check room type when both types are known.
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


def pair_violations(first, first_value, second, second_value):
    violations = []

    first_slots = occupied_slots(first, first_value)
    second_slots = occupied_slots(second, second_value)

    # Resource conflicts require overlapping periods.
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

    # Check individual session constraints.
    for session_id, value in assignment.items():

        if session_id not in sessions:
            violations.append(("grid", (session_id,)))
            continue

        session = sessions[session_id]
        valid_ids.append(session_id)

        for violation in unary_violations(inst, session, value):
            violations.append(
                (violation, (session_id,))
            )

    # Check conflicts between assigned sessions.
    for first_id, second_id in combinations(valid_ids, 2):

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


def is_consistent(inst, assignment, session_id, value):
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