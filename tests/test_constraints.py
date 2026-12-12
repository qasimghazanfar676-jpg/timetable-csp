import json

import pytest

from ttsched.model import Room, Session, Instance, load_instance
from ttsched.constraints import hard_violations, is_consistent


@pytest.fixture
def instance():
    return Instance(
        name="Constraint Test",
        days=5,
        slots=[0, 1, 2, 3, 5, 6, 7],
        rooms=[
            Room("R1", 40, "lecture"),
            Room("R2", 40, "lecture"),
            Room("R3", 10, "lecture"),
            Room("L1", 40, "lab")
        ],
        sessions=[
            Session(
                "S1", "Course A", "G1",
                "I1", ("A",), 30, 2
            ),
            Session(
                "S2", "Course B", "G1",
                "I1", ("B",), 30
            ),
            Session(
                "S3", "Course C", "G1",
                "I2", ("A",), 30
            ),
            Session(
                "S4", "Course D", "G1",
                "I3", ("C",), 30
            )
        ],
        instructor_unavailable={
            "I1": {(4, 0)}
        },
        synthetic=True
    )


def violation_types(inst, assignment):
    return {
        kind
        for kind, ids in hard_violations(inst, assignment)
    }


def test_valid_assignment(instance):
    assignment = {
        "S1": (0, 0, "R1"),
        "S2": (0, 2, "R1"),
        "S3": (1, 0, "R2"),
        "S4": (0, 0, "R2")
    }

    assert hard_violations(instance, assignment) == []


def test_instructor_conflict(instance):
    assignment = {
        "S1": (0, 0, "R1"),
        "S2": (0, 1, "R2")
    }

    assert violation_types(instance, assignment) == {
        "instructor"
    }


def test_room_conflict(instance):
    assignment = {
        "S1": (0, 0, "R1"),
        "S4": (0, 1, "R1")
    }

    assert violation_types(instance, assignment) == {
        "room"
    }


def test_section_conflict(instance):
    assignment = {
        "S1": (0, 0, "R1"),
        "S3": (0, 1, "R2")
    }

    assert violation_types(instance, assignment) == {
        "section"
    }


def test_capacity(instance):
    assert violation_types(
        instance, {"S1": (0, 0, "R3")}
    ) == {"capacity"}


def test_room_kind(instance):
    assert violation_types(
        instance, {"S1": (0, 0, "L1")}
    ) == {"kind"}


def test_unavailability(instance):
    assert violation_types(
        instance, {"S1": (4, 0, "R1")}
    ) == {"unavailable"}


def test_invalid_day(instance):
    assert violation_types(
        instance, {"S1": (5, 0, "R1")}
    ) == {"grid"}


def test_lunch_overlap(instance):
    assert violation_types(
        instance, {"S1": (0, 3, "R1")}
    ) == {"grid"}


def test_invalid_room(instance):
    assert violation_types(
        instance, {"S1": (0, 0, "INVALID")}
    ) == {"grid"}


def test_incremental_consistency(instance):
    assignment = {
        "S1": (0, 0, "R1")
    }

    assert not is_consistent(
        instance, assignment, "S2", (0, 1, "R2")
    )

    assert not is_consistent(
        instance, assignment, "S3", (0, 1, "R2")
    )

    assert not is_consistent(
        instance, assignment, "S4", (0, 1, "R1")
    )

    assert is_consistent(
        instance, assignment, "S4", (0, 1, "R2")
    )


def test_real_timetable():
    inst = load_instance("data/real_instance.json")

    with open(
        "data/real_assignment.json", encoding="utf-8"
    ) as file:
        assignment = json.load(file)

    assert hard_violations(inst, assignment) == []