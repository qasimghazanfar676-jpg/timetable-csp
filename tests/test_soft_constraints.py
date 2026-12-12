import json

import pytest

from ttsched.model import (
    Room,
    Session,
    Instance,
    load_instance
)

from ttsched.constraints import (
    soft_penalty,
    DEFAULT_WEIGHTS,
    hard_violations
)


@pytest.fixture
def instance():

    return Instance(
        name="Soft constraint test",
        days=5,
        slots=[0, 1, 2, 3, 5, 6, 7],
        rooms=[
            Room("R1", 40, "lecture"),
            Room("R2", 40, "lecture")
        ],
        sessions=[
            Session(
                "S1", "Course A", "G1",
                "I1", ("A",), 30
            ),
            Session(
                "S2", "Course B", "G1",
                "I1", ("A",), 30
            ),
            Session(
                "S3", "Course A", "G1",
                "I1", ("A",), 30
            )
        ],
        synthetic=True
    )


def test_empty_assignment(instance):

    total, breakdown = soft_penalty(
        instance, {}
    )

    assert total == 0

    assert all(
        value == 0
        for value in breakdown.values()
    )


def test_student_gap(instance):

    assignment = {
        "S1": (0, 1, "R1"),
        "S2": (0, 3, "R1")
    }

    total, breakdown = soft_penalty(
        instance, assignment
    )

    assert breakdown["student_gaps"] == 1
    assert breakdown["instructor_gaps"] == 1
    assert total == 5.0


def test_no_gaps(instance):

    assignment = {
        "S1": (0, 1, "R1"),
        "S2": (0, 2, "R1")
    }

    total, breakdown = soft_penalty(
        instance, assignment
    )

    assert breakdown["student_gaps"] == 0
    assert breakdown["instructor_gaps"] == 0
    assert total == 0


def test_lunch_not_counted(instance):

    assignment = {
        "S1": (0, 3, "R1"),
        "S2": (0, 5, "R1")
    }

    total, breakdown = soft_penalty(
        instance, assignment
    )

    assert breakdown["student_gaps"] == 0
    assert breakdown["instructor_gaps"] == 0


def test_early_class(instance):

    total, breakdown = soft_penalty(
        instance,
        {"S1": (0, 0, "R1")}
    )

    assert breakdown["early_classes"] == 1
    assert total == 1.0


def test_late_class(instance):

    total, breakdown = soft_penalty(
        instance,
        {"S1": (0, 7, "R1")}
    )

    assert breakdown["late_classes"] == 1
    assert total == 1.0


def test_course_distribution(instance):

    assignment = {
        "S1": (0, 1, "R1"),
        "S3": (0, 2, "R1")
    }

    total, breakdown = soft_penalty(
        instance, assignment
    )

    assert breakdown["course_distribution"] == 1
    assert total == 2.0


def test_course_different_days(instance):

    assignment = {
        "S1": (0, 1, "R1"),
        "S3": (1, 1, "R1")
    }

    total, breakdown = soft_penalty(
        instance, assignment
    )

    assert breakdown["course_distribution"] == 0
    assert total == 0


def test_custom_weights(instance):

    assignment = {
        "S1": (0, 1, "R1"),
        "S2": (0, 3, "R1")
    }

    total, breakdown = soft_penalty(
        instance,
        assignment,
        weights={
            "student_gaps": 10,
            "instructor_gaps": 5
        }
    )

    assert total == 15


def test_zero_weights(instance):

    weights = {
        key: 0
        for key in DEFAULT_WEIGHTS
    }

    assignment = {
        "S1": (0, 0, "R1"),
        "S2": (0, 7, "R1")
    }

    total, breakdown = soft_penalty(
        instance, assignment, weights
    )

    assert total == 0

    assert breakdown["student_gaps"] > 0


def test_negative_weights(instance):

    with pytest.raises(ValueError):

        soft_penalty(
            instance,
            {},
            weights={"student_gaps": -1}
        )


def test_unknown_weights(instance):

    with pytest.raises(ValueError):

        soft_penalty(
            instance,
            {},
            weights={"invalid_weight": 5}
        )


def test_multi_period_session(instance):

    instance.sessions[0].duration = 2

    assignment = {
        "S1": (0, 1, "R1"),
        "S2": (0, 3, "R1")
    }

    total, breakdown = soft_penalty(
        instance, assignment
    )

    assert breakdown["student_gaps"] == 0
    assert breakdown["instructor_gaps"] == 0
    assert total == 0


def test_multi_period_late_class(instance):

    instance.sessions[0].duration = 2

    assignment = {
        "S1": (0, 6, "R1")
    }

    total, breakdown = soft_penalty(
        instance, assignment
    )

    assert breakdown["late_classes"] == 1
    assert total == 1


def test_real_timetable_penalty():

    inst = load_instance(
        "data/real_instance.json"
    )

    with open(
        "data/real_assignment.json",
        encoding="utf-8"
    ) as file:

        assignment = json.load(file)

    assert hard_violations(
        inst, assignment
    ) == []

    total, breakdown = soft_penalty(
        inst, assignment
    )

    assert total >= 0

    assert set(breakdown) == set(DEFAULT_WEIGHTS)

    assert total == sum(
        breakdown[key] * DEFAULT_WEIGHTS[key]
        for key in breakdown
    )


def test_determinism(instance):

    assignment = {
        "S1": (0, 0, "R1"),
        "S2": (0, 3, "R1"),
        "S3": (0, 7, "R1")
    }

    first = soft_penalty(
        instance, assignment
    )

    second = soft_penalty(
        instance, assignment
    )

    assert first == second