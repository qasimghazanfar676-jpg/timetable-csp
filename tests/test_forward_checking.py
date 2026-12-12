import pytest

from ttsched.model import Room, Session, Instance

from ttsched.csp_solver import (
    solve,
    count_solutions
)

from ttsched.constraints import hard_violations
from ttsched.generator import make_instance


CONFIGURATIONS = [
    {"fc": True},

    {
        "fc": True,
        "mrv": True
    },

    {
        "fc": True,
        "mrv": True,
        "degree": True
    },

    {
        "fc": True,
        "mrv": True,
        "degree": True,
        "lcv": True
    }
]


def tiny_instance():

    return Instance(
        name="Tiny forward checking test",
        days=1,
        slots=[0, 1],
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
                "I1", ("B",), 30
            ),
            Session(
                "S3", "Course C", "G1",
                "I2", ("A",), 30
            )
        ],
        synthetic=True
    )


@pytest.mark.parametrize("options", CONFIGURATIONS)
def test_fc_validity(options):

    inst = make_instance(30, seed=42)

    assignment, stats = solve(
        inst,
        time_limit=10,
        **options
    )

    assert stats["status"] == "solved"
    assert len(assignment) == 30
    assert hard_violations(inst, assignment) == []


@pytest.mark.parametrize("options", CONFIGURATIONS)
def test_fc_solution_counts(options):

    inst = tiny_instance()

    baseline_count = count_solutions(inst)

    improved_count = count_solutions(
        inst, **options
    )

    assert baseline_count == 8
    assert improved_count == baseline_count


@pytest.mark.parametrize("options", CONFIGURATIONS)
def test_fc_impossible(options):

    inst = make_instance(
        2, seed=42, solvable=False
    )

    assignment, stats = solve(
        inst,
        time_limit=5,
        **options
    )

    assert assignment is None
    assert stats["status"] == "no_solution"


@pytest.mark.parametrize("options", CONFIGURATIONS)
def test_fc_determinism(options):

    inst = tiny_instance()

    first, first_stats = solve(inst, **options)
    second, second_stats = solve(inst, **options)

    assert first == second

    for key in [
        "nodes",
        "backtracks",
        "max_depth",
        "peak_domain_entries"
    ]:

        assert first_stats[key] == second_stats[key]


def test_fc_timeout():

    inst = make_instance(30, seed=42)

    assignment, stats = solve(
        inst,
        fc=True,
        time_limit=0
    )

    assert assignment is None
    assert stats["status"] == "timeout"


def test_fc_domain_wipeout():

    inst = make_instance(
        2, seed=42, solvable=False
    )

    assignment, stats = solve(inst, fc=True)

    assert assignment is None
    assert stats["status"] == "no_solution"
    assert stats["backtracks"] > 0


def test_fc_trail_restoration():

    inst = Instance(
        name="Trail restoration test",
        days=1,
        slots=[0, 1],
        rooms=[
            Room("R1", 40, "lecture")
        ],
        sessions=[
            Session(
                "S1", "Course A", "G1",
                "I1", ("A",), 30
            ),
            Session(
                "S2", "Course B", "G1",
                "I2", ("B",), 30
            )
        ],
        instructor_unavailable={
            "I2": {(0, 1)}
        },
        synthetic=True
    )

    assignment, stats = solve(inst, fc=True)

    assert stats["status"] == "solved"
    assert stats["backtracks"] > 0

    assert assignment["S1"] == (0, 1, "R1")
    assert assignment["S2"] == (0, 0, "R1")

    assert hard_violations(inst, assignment) == []

    assert count_solutions(
        inst, fc=True
    ) == count_solutions(inst) == 1


def test_fc_multi_period_sessions():

    inst = Instance(
        name="Multi-period forward checking test",
        days=1,
        slots=[0, 1, 2, 3],
        rooms=[
            Room("R1", 40, "lecture")
        ],
        sessions=[
            Session(
                "S1", "Course A", "G1",
                "I1", ("A",), 30, 2
            ),
            Session(
                "S2", "Course B", "G1",
                "I2", ("B",), 30, 2
            )
        ],
        synthetic=True
    )

    assignment, stats = solve(inst, fc=True)

    assert stats["status"] == "solved"
    assert hard_violations(inst, assignment) == []

    assert count_solutions(
        inst, fc=True
    ) == count_solutions(inst) == 2