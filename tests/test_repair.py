import pytest

from ttsched.dataset_io import (
    example_dataset,
    to_instance
)

from ttsched.constraints import (
    hard_violations,
    soft_penalty
)

from ttsched.repair import (
    repair_timetable,
    repair_violations,
    restriction_violations,
    changed_sessions,
    validate_restrictions
)


@pytest.fixture
def instance():

    return to_instance(
        example_dataset()
    )


@pytest.fixture
def original():

    return {
        "S001": (0, 2, "R101"),
        "S002": (0, 0, "LAB01")
    }


def test_no_disruption(instance, original):

    repaired, stats = repair_timetable(
        instance,
        original
    )

    assert repaired == original

    assert stats["success"] is True

    assert stats["changed_count"] == 0


def test_instructor_restriction(instance, original):

    restrictions = [{
        "type": "instructor_unavailable",
        "instructor": "Instructor A",
        "day": 0,
        "slot": 2
    }]

    repaired, stats = repair_timetable(
        instance,
        original,
        restrictions,
        time_limit=2
    )

    assert stats["success"] is True

    assert stats["changed_count"] == 1

    assert repaired["S001"] != original["S001"]

    assert repaired["S002"] == original["S002"]

    assert repair_violations(
        instance,
        repaired,
        restrictions
    ) == []


def test_room_restriction(instance, original):

    restrictions = [{
        "type": "room_unavailable",
        "room": "LAB01",
        "day": 0,
        "slot": 1
    }]

    repaired, stats = repair_timetable(
        instance,
        original,
        restrictions,
        time_limit=2
    )

    assert stats["success"] is True

    assert stats["changed_count"] == 1

    assert repaired["S001"] == original["S001"]

    assert repair_violations(
        instance,
        repaired,
        restrictions
    ) == []


def test_reschedule_session(instance, original):

    restrictions = [{
        "type": "reschedule_session",
        "session_id": "S001",
        "day": 2,
        "slot": 3,
        "room": "R101"
    }]

    repaired, stats = repair_timetable(
        instance,
        original,
        restrictions
    )

    assert stats["success"] is True

    assert repaired["S001"] == (
        2, 3, "R101"
    )

    assert stats["changed_count"] == 1


def test_reschedule_any_room(instance, original):

    restrictions = [{
        "type": "reschedule_session",
        "session_id": "S001",
        "day": 1,
        "slot": 1
    }]

    repaired, stats = repair_timetable(
        instance,
        original,
        restrictions
    )

    assert stats["success"] is True

    assert repaired["S001"][:2] == (1, 1)


def test_original_unchanged(instance, original):

    snapshot = original.copy()

    restrictions = [{
        "type": "room_unavailable",
        "room": "R101",
        "day": 0,
        "slot": 2
    }]

    repair_timetable(
        instance,
        original,
        restrictions
    )

    assert original == snapshot


def test_multiple_restrictions(instance, original):

    restrictions = [
        {
            "type": "room_unavailable",
            "room": "R101",
            "day": 0,
            "slot": 2
        },
        {
            "type": "instructor_unavailable",
            "instructor": "Instructor B",
            "day": 0,
            "slot": 0
        }
    ]

    repaired, stats = repair_timetable(
        instance,
        original,
        restrictions
    )

    assert stats["success"] is True

    assert stats["changed_count"] == 2

    assert repair_violations(
        instance,
        repaired,
        restrictions
    ) == []


def test_impossible_repair(instance, original):

    restrictions = [{
        "type": "reschedule_session",
        "session_id": "S001",
        "day": 0,
        "slot": 0,
        "room": "R101"
    }]

    repaired, stats = repair_timetable(
        instance,
        original,
        restrictions,
        time_limit=1
    )

    # Instructor A is already unavailable
    # at Monday slot zero.

    assert repaired is None

    assert stats["success"] is False


def test_repair_timeout(instance, original):

    restrictions = [{
        "type": "room_unavailable",
        "room": "R101",
        "day": 0,
        "slot": 2
    }]

    repaired, stats = repair_timetable(
        instance,
        original,
        restrictions,
        time_limit=0
    )

    assert repaired is None

    assert stats["timed_out"] is True


def test_multi_period_restriction(instance):

    session = next(
        s for s in instance.sessions
        if s.id == "S002"
    )

    restrictions = [{
        "type": "room_unavailable",
        "room": "LAB01",
        "day": 0,
        "slot": 1
    }]

    violations = restriction_violations(
        session,
        (0, 0, "LAB01"),
        restrictions
    )

    assert violations == [
        "room_unavailable"
    ]


def test_extended_repair(instance, original):

    restrictions = [{
        "type": "reschedule_session",
        "session_id": "S001",
        "day": 0,
        "slot": 0
    }]

    # Remove the original instructor restriction
    # so the requested period is available.

    instance.instructor_unavailable = {}

    repaired, stats = repair_timetable(
        instance,
        original,
        restrictions,
        time_limit=3
    )

    assert stats["success"] is True

    assert stats["phase"] == "extended_repair"

    assert stats["changed_count"] == 2

    assert hard_violations(
        instance, repaired
    ) == []


def test_missing_session_repair(instance, original):

    original.pop("S001")

    repaired, stats = repair_timetable(
        instance,
        original,
        time_limit=2
    )

    assert stats["success"] is True

    assert len(repaired) == 2

    assert stats["changed_count"] == 1


def test_custom_weights(instance, original):

    weights = {
        "student_gaps": 10,
        "early_classes": 8
    }

    restrictions = [{
        "type": "room_unavailable",
        "room": "R101",
        "day": 0,
        "slot": 2
    }]

    repaired, stats = repair_timetable(
        instance,
        original,
        restrictions,
        weights=weights
    )

    expected, _ = soft_penalty(
        instance,
        repaired,
        weights=weights
    )

    assert stats["soft_penalty"] == expected


def test_json_assignment_compatibility(
    instance, original
):

    original = {
        sid: list(value)
        for sid, value in original.items()
    }

    repaired, stats = repair_timetable(
        instance,
        original
    )

    assert stats["success"] is True

    assert stats["changed_count"] == 0


def test_changed_sessions(original):

    repaired = original.copy()

    repaired["S001"] = (
        1, 2, "R101"
    )

    assert changed_sessions(
        original,
        repaired
    ) == ["S001"]


@pytest.mark.parametrize(
    "restriction",
    [
        {
            "type": "unknown",
            "day": 0,
            "slot": 0
        },
        {
            "type": "room_unavailable",
            "room": "Unknown",
            "day": 0,
            "slot": 0
        },
        {
            "type": "instructor_unavailable",
            "instructor": "Unknown",
            "day": 0,
            "slot": 0
        },
        {
            "type": "reschedule_session",
            "session_id": "Unknown",
            "day": 0,
            "slot": 0
        },
        {
            "type": "room_unavailable",
            "room": "R101",
            "day": 20,
            "slot": 0
        }
    ]
)
def test_invalid_restrictions(
    instance,
    restriction
):

    with pytest.raises(ValueError):

        validate_restrictions(
            instance,
            [restriction]
        )