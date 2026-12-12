import math
import random

from ttsched.model import Room, Session, Instance
from ttsched.constraints import hard_violations


def _generate(n_sessions, seed, tightness=0.6, solvable=True):

    if n_sessions < 1:
        raise ValueError("Session count must be positive.")

    if not 0 < tightness <= 1:
        raise ValueError("Tightness must be between 0 and 1.")

    rng = random.Random(seed)

    days = 5
    slots = [0, 1, 2, 3, 5, 6, 7]

    periods = [
        (day, slot)
        for day in range(days)
        for slot in slots
    ]

    # Higher tightness means fewer available resources.
    n_rooms = max(
        1,
        math.ceil(n_sessions / (len(periods) * tightness))
    )

    n_instructors = max(
        1,
        math.ceil(n_sessions / (12 * tightness))
    )

    n_sections = max(
        1,
        math.ceil(n_sessions / (15 * tightness))
    )

    rooms = [
        Room(f"R{i:03}", 60, "lecture")
        for i in range(1, n_rooms + 1)
    ]

    instructors = [
        f"I{i:03}"
        for i in range(1, n_instructors + 1)
    ]

    sections = [
        f"G{i:03}"
        for i in range(1, n_sections + 1)
    ]

    instance = Instance(
        name=f"Synthetic-{n_sessions}-seed-{seed}",
        days=days,
        slots=slots,
        rooms=rooms,
        sessions=[],
        instructor_unavailable={},
        synthetic=True
    )

    if not solvable:

        if n_sessions < 2:
            raise ValueError(
                "An impossible instance requires at least two sessions."
            )

        instance.name += "-impossible"

        # Leave exactly n_sessions - 1 available periods,
        # or all periods if the session count is larger.
        available_count = min(
            n_sessions - 1, len(periods)
        )

        instance.instructor_unavailable["I001"] = set(
            periods[available_count:]
        )

        # Every session requires the same instructor.
        for i in range(n_sessions):
            instance.sessions.append(
                Session(
                    id=f"S{i + 1:03}",
                    course=f"Course-{i + 1:03}",
                    group="Gp-01",
                    instructor="I001",
                    sections=(sections[i % n_sections],),
                    size=rng.randint(20, 60),
                    duration=1,
                    kind="lecture"
                )
            )

        return instance, None

    planted = {}

    room_busy = set()
    instructor_busy = set()
    section_busy = set()

    # Build a valid timetable before deriving the dataset.
    for i in range(n_sessions):

        candidates = []

        for day, slot in periods:

            free_rooms = [
                room.id
                for room in rooms
                if (day, slot, room.id) not in room_busy
            ]

            free_instructors = [
                instructor
                for instructor in instructors
                if (day, slot, instructor)
                not in instructor_busy
            ]

            free_sections = [
                section
                for section in sections
                if (day, slot, section) not in section_busy
            ]

            if free_rooms and free_instructors and free_sections:
                candidates.append(
                    (
                        day,
                        slot,
                        free_rooms,
                        free_instructors,
                        free_sections
                    )
                )

        if not candidates:
            raise RuntimeError(
                "Unable to construct planted timetable."
            )

        day, slot, free_rooms, free_instructors, free_sections = (
            rng.choice(candidates)
        )

        room_id = rng.choice(free_rooms)
        instructor = rng.choice(free_instructors)
        section = rng.choice(free_sections)

        session = Session(
            id=f"S{i + 1:03}",
            course=f"Course-{i + 1:03}",
            group="Gp-01",
            instructor=instructor,
            sections=(section,),
            size=rng.randint(20, 60),
            duration=1,
            kind="lecture"
        )

        instance.sessions.append(session)

        planted[session.id] = (
            day, slot, room_id
        )

        room_busy.add((day, slot, room_id))
        instructor_busy.add((day, slot, instructor))
        section_busy.add((day, slot, section))

    # Independently verify the planted solution.
    if hard_violations(instance, planted):
        raise RuntimeError(
            "Generated timetable contains hard violations."
        )

    return instance, planted


def make_instance(
    n_sessions,
    seed,
    tightness=0.6,
    solvable=True
):
    instance, _ = _generate(
        n_sessions, seed, tightness, solvable
    )

    return instance


def make_planted_instance(
    n_sessions,
    seed,
    tightness=0.6
):
    return _generate(
        n_sessions, seed, tightness, True
    )