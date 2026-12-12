import pytest

from ttsched.generator import (
    make_instance,
    make_planted_instance
)

from ttsched.constraints import hard_violations
from ttsched.csp_solver import solve


@pytest.mark.parametrize(
    "n_sessions", [30, 60, 100, 150]
)
def test_generated_instance(n_sessions):

    inst, planted = make_planted_instance(
        n_sessions, seed=42
    )

    assert inst.synthetic is True
    assert len(inst.sessions) == n_sessions
    assert len(planted) == n_sessions

    assert hard_violations(inst, planted) == []


def test_same_seed():

    first, assignment1 = make_planted_instance(
        60, seed=42
    )

    second, assignment2 = make_planted_instance(
        60, seed=42
    )

    assert first == second
    assert assignment1 == assignment2


def test_different_seeds():

    first = make_instance(60, seed=42)
    second = make_instance(60, seed=43)

    assert first.sessions != second.sessions


def test_unique_identifiers():

    inst = make_instance(100, seed=42)

    ids = [session.id for session in inst.sessions]

    assert len(ids) == len(set(ids))


def test_impossible_instance():

    inst = make_instance(
        30, seed=42, solvable=False
    )

    instructors = {
        session.instructor
        for session in inst.sessions
    }

    assert len(instructors) == 1

    total_periods = inst.days * len(inst.slots)

    unavailable = len(
        inst.instructor_unavailable["I001"]
    )

    available_periods = total_periods - unavailable

    assert len(inst.sessions) > available_periods


def test_small_impossible_solver():

    inst = make_instance(
        2, seed=42, solvable=False
    )

    assignment, stats = solve(
        inst, time_limit=5
    )

    assert assignment is None
    assert stats["status"] == "no_solution"


def test_tightness():

    loose = make_instance(
        100, seed=42, tightness=0.3
    )

    tight = make_instance(
        100, seed=42, tightness=0.9
    )

    assert len(tight.rooms) < len(loose.rooms)

    assert len({
        s.instructor for s in tight.sessions
    }) <= len({
        s.instructor for s in loose.sessions
    })


@pytest.mark.parametrize(
    "tightness", [0.3, 0.6, 0.9, 1.0]
)
def test_planted_tightness(tightness):

    inst, planted = make_planted_instance(
        100,
        seed=42,
        tightness=tightness
    )

    assert hard_violations(inst, planted) == []


@pytest.mark.parametrize(
    "tightness", [0, -1, 1.5]
)
def test_invalid_tightness(tightness):

    with pytest.raises(ValueError):
        make_instance(
            30, seed=42, tightness=tightness
        )


def test_invalid_session_count():

    with pytest.raises(ValueError):
        make_instance(0, seed=42)