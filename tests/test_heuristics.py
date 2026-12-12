import pytest

from ttsched.model import Room, Session, Instance

from ttsched.csp_solver import (
    solve,
    count_solutions
)

from ttsched.constraints import hard_violations
from ttsched.generator import make_instance


CONFIGURATIONS = [
    {"mrv": True},
    {"mrv": True, "degree": True},
    {"mrv": True, "degree": True, "lcv": True}
]


def tiny_instance():

    return Instance(
        name="Tiny synthetic heuristic test",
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
def test_heuristic_validity(options):

    inst = make_instance(10, seed=42)

    assignment, stats = solve(
        inst,
        time_limit=10,
        **options
    )

    assert stats["status"] == "solved"
    assert len(assignment) == len(inst.sessions)
    assert hard_violations(inst, assignment) == []


@pytest.mark.parametrize("options", CONFIGURATIONS)
def test_solution_counts(options):

    inst = tiny_instance()

    baseline_count = count_solutions(inst)

    improved_count = count_solutions(
        inst, **options
    )

    assert baseline_count == 8
    assert improved_count == baseline_count


@pytest.mark.parametrize("options", CONFIGURATIONS)
def test_heuristic_determinism(options):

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


@pytest.mark.parametrize("options", CONFIGURATIONS)
def test_heuristic_impossible(options):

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
def test_heuristic_timeout(options):

    inst = make_instance(30, seed=42)

    assignment, stats = solve(
        inst,
        time_limit=0,
        **options
    )

    assert assignment is None
    assert stats["status"] == "timeout"