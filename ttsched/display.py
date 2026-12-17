from ttsched.preferences import normalize_weights
import csv
import io
import json
from collections import defaultdict

from ttsched.constraints import (
    hard_violations,
    soft_penalty,
    DEFAULT_WEIGHTS
)


DAY_NAMES = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday"
]


def day_name(day):

    if 0 <= day < len(DAY_NAMES):
        return DAY_NAMES[day]

    return f"Day {day + 1}"


def slot_label(slot):

    hour = 8 + slot

    return f"{hour:02d}:00 - {hour + 1:02d}:00"


def get_filter_options(inst):

    return {
        "sections": sorted({
            section
            for session in inst.sessions
            for section in session.sections
        }),
        "instructors": sorted({
            session.instructor
            for session in inst.sessions
        }),
        "rooms": sorted({
            room.id
            for room in inst.rooms
        })
    }


def assignment_rows(
    inst,
    assignment,
    section=None,
    instructor=None,
    room=None
):

    rows = []

    for session in inst.sessions:

        if session.id not in assignment:
            continue

        day, slot, room_id = assignment[session.id]

        if (
            section is not None
            and section not in session.sections
        ):
            continue

        if (
            instructor is not None
            and session.instructor != instructor
        ):
            continue

        if (
            room is not None
            and room_id != room
        ):
            continue

        rows.append({
            "session_id": session.id,
            "course": session.course,
            "group": session.group,
            "sections": ", ".join(session.sections),
            "instructor": session.instructor,
            "day": day_name(day),
            "day_index": day,
            "slot": slot,
            "time": slot_label(slot),
            "duration": session.duration,
            "room": room_id,
            "kind": session.kind
        })

    return sorted(
        rows,
        key=lambda row: (
            row["day_index"],
            row["slot"],
            row["room"],
            row["session_id"]
        )
    )


def build_weekly_grid(
    inst,
    assignment,
    section=None,
    instructor=None,
    room=None
):

    rows = assignment_rows(
        inst,
        assignment,
        section=section,
        instructor=instructor,
        room=room
    )

    cells = defaultdict(list)

    for row in rows:

        for offset in range(row["duration"]):

            slot = row["slot"] + offset

            if (
                not 0 <= row["day_index"] < inst.days
                or slot not in inst.slots
            ):
                continue

            label = (
                f"{row['course']}\n"
                f"{row['room']} | {row['instructor']}"
            )

            if offset > 0:
                label += " (cont.)"

            cells[
                (row["day_index"], slot)
            ].append(label)

    grid = []

    if not inst.slots:
        return grid

    for slot in range(
        min(inst.slots),
        max(inst.slots) + 1
    ):

        row = {
            "Time": slot_label(slot)
        }

        for day in range(inst.days):

            if slot not in inst.slots:

                content = "BREAK"

            else:

                content = "\n\n".join(
                    cells[(day, slot)]
                )

            row[day_name(day)] = content

        grid.append(row)

    return grid


def timetable_summary(inst, assignment, weights=None, restrictions=None):

    weights = normalize_weights(weights)

    expected_ids = {
        session.id
        for session in inst.sessions
    }

    assigned_ids = set(assignment)

    missing = expected_ids - assigned_ids
    unknown = assigned_ids - expected_ids

    violations = hard_violations(
        inst, assignment
    )

    if restrictions:
        from ttsched.repair import restriction_violations, validate_restrictions
        validate_restrictions(inst, restrictions)
        for session in inst.sessions:
            if session.id in assignment:
                violations.extend(
                    (kind, (session.id,))
                    for kind in restriction_violations(
                        session, assignment[session.id], restrictions
                    )
                )
    penalty, breakdown = soft_penalty(
        inst, assignment
    , weights=weights)

    valid = (
        not missing
        and not unknown
        and not violations
    )

    return {
        "weights": weights,
        "total_sessions": len(inst.sessions),
        "assigned_sessions": len(
            expected_ids & assigned_ids
        ),
        "missing_sessions": sorted(missing),
        "unknown_sessions": sorted(unknown),
        "hard_violations": len(violations),
        "violation_details": violations,
        "soft_penalty": penalty,
        "soft_breakdown": breakdown,
        "valid": valid
    }


def penalty_rows(summary):

    weights = normalize_weights(summary.get("weights"))

    return [
        {
            "Constraint": key.replace(
                "_", " "
            ).title(),
            "Count": count,
            "Weight": weights[key],
            "Penalty": (
                count * weights[key]
            )
        }

        for key, count in
        summary["soft_breakdown"].items()
    ]


def export_csv(inst, assignment):

    rows = assignment_rows(inst, assignment)

    columns = [
        "session_id",
        "course",
        "group",
        "sections",
        "instructor",
        "day",
        "slot",
        "time",
        "duration",
        "room",
        "kind"
    ]

    buffer = io.StringIO()

    writer = csv.DictWriter(
        buffer,
        fieldnames=columns,
        extrasaction="ignore"
    )

    writer.writeheader()
    writer.writerows(rows)

    return buffer.getvalue()


def export_json(assignment):

    return json.dumps(
        assignment,
        indent=4,
        sort_keys=True
    )


def export_report(
    inst,
    assignment,
    method,
    stats
, weights=None):

    return json.dumps(
        {
            "instance": inst.name,
            "algorithm": method,
            "summary": timetable_summary(
                inst, assignment, weights=weights,
                restrictions=stats.get("restrictions", [])
            ),
            "statistics": stats,
            "assignment": assignment
        },
        indent=4
    )