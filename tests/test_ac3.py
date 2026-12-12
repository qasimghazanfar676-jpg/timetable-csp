import pytest

from ttsched.model import Room, Session, Instance

from ttsched.csp_solver import (
    solve,
    count_solutions
)

from ttsched.constraints import hard_violations
from ttsched.generator import make_instance


MODES = ["pre", "mac"]


def tiny_instance():

    return Instance(
        name="Tiny AC-3 test",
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


@pytest.mark.parametrize("mode", MODES)
def test_ac3_validity(mode):

    inst = make_instance(30, seed=42)

    assignment, stats = solve(
        inst,
        mrv=True,
        degree=True,
        lcv=True,
        fc=True,
        ac3=mode,
        time_limit=10
    )

    assert stats["status"] == "solved"
    assert len(assignment) == 30
    assert hard_violations(inst, assignment) == []


@pytest.mark.parametrize("mode", MODES)
def test_ac3_solution_counts(mode):

    inst = tiny_instance()

    baseline_count = count_solutions(inst)

    improved_count = count_solutions(
        inst,
        mrv=True,
        degree=True,
        lcv=True,
        fc=True,
        ac3=mode
    )

    assert baseline_count == 8
    assert improved_count == baseline_count


@pytest.mark.parametrize("mode", MODES)
def test_ac3_impossible(mode):

    inst = make_instance(
        2, seed=42, solvable=False
    )

    assignment, stats = solve(
        inst,
        fc=True,
        ac3=mode,
        time_limit=5
    )

    assert assignment is None
    assert stats["status"] == "no_solution"
    assert stats["nodes"] == 0
    assert stats["preprocessing_failed"] is True
    assert stats["values_pruned_ac3"] > 0


@pytest.mark.parametrize("mode", MODES)
def test_ac3_timeout(mode):

    inst = make_instance(30, seed=42)

    assignment, stats = solve(
        inst,
        fc=True,
        ac3=mode,
        time_limit=0
    )

    assert assignment is None
    assert stats["status"] == "timeout"


@pytest.mark.parametrize("mode", MODES)
def test_ac3_determinism(mode):

    inst = tiny_instance()

    options = {
        "mrv": True,
        "degree": True,
        "lcv": True,
        "fc": True,
        "ac3": mode
    }

    first, first_stats = solve(inst, **options)

    second, second_stats = solve(inst, **options)

    assert first == second

    for key in [
        "nodes",
        "backtracks",
        "max_depth",
        "peak_domain_entries",
        "arcs_checked",
        "arcs_revised",
        "values_pruned_ac3"
    ]:

        assert first_stats[key] == second_stats[key]


@pytest.mark.parametrize("mode", MODES)
def test_ac3_multi_period(mode):

    inst = Instance(
        name="Multi-period AC-3 test",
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
                "I1", ("B",), 30, 2
            )
        ],
        synthetic=True
    )

    assignment, stats = solve(
        inst, fc=True, ac3=mode
    )

    assert stats["status"] == "solved"
    assert hard_violations(inst, assignment) == []

    assert count_solutions(
        inst, fc=True, ac3=mode
    ) == count_solutions(inst) == 2


def test_ac3_preprocessing_pruning():

    inst = Instance(
        name="AC-3 preprocessing test",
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
                "I1", ("B",), 30
            )
        ],
        instructor_unavailable={
            "I1": set()
        },
        synthetic=True
    )

    # S1 requires two periods while S2 requires one.
    # Both share an instructor, making overlap unavoidable.

    inst.sessions[0].duration = 2

    assignment, stats = solve(
        inst, fc=True, ac3="pre"
    )

    assert assignment is None
    assert stats["status"] == "no_solution"
    assert stats["nodes"] == 0
    assert stats["arcs_revised"] > 0


def test_mac_detects_failure_during_search():

    inst = Instance(
        name="Three sessions and two periods",
        days=1,
        slots=[0, 1],
        rooms=[
            Room("R1", 40, "lecture")
        ],
        sessions=[
            Session(
                f"S{i}", f"Course-{i}", "G1",
                "I1", (f"G{i}",), 30
            )
            for i in range(1, 4)
        ],
        synthetic=True
    )

    pre_assignment, pre_stats = solve(
        inst, fc=True, ac3="pre"
    )

    mac_assignment, mac_stats = solve(
        inst, fc=True, ac3="mac"
    )

    assert pre_assignment is None
    assert mac_assignment is None

    assert pre_stats["status"] == "no_solution"
    assert mac_stats["status"] == "no_solution"

    assert not pre_stats["preprocessing_failed"]
    assert not mac_stats["preprocessing_failed"]

    assert mac_stats["values_pruned_ac3"] > 0

    assert mac_stats["nodes"] < pre_stats["nodes"]


def test_ac3_different_days_support():

    inst = Instance(
        name="Different days support",
        days=2,
        slots=[0],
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
                "I1", ("B",), 30
            )
        ],
        synthetic=True
    )

    assert count_solutions(inst) == 2

    for mode in MODES:

        assert count_solutions(
            inst, fc=True, ac3=mode
        ) == 2