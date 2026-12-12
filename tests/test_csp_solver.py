import pytest

from ttsched.model import Room, Session, Instance
from ttsched.constraints import hard_violations
from ttsched.csp_solver import solve


def make_small_instance():
    return Instance(
        name="Small synthetic instance",
        days=2,
        slots=[0, 1, 2],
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


def test_baseline_solvable():
    inst = make_small_instance()

    assignment, stats = solve(inst)

    assert stats["status"] == "solved"
    assert assignment is not None
    assert len(assignment) == len(inst.sessions)
    assert hard_violations(inst, assignment) == []


def test_baseline_impossible():
    inst = Instance(
        name="Impossible synthetic instance",
        days=1,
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
                "I1", ("A",), 30
            )
        ],
        synthetic=True
    )

    assignment, stats = solve(inst)

    assert assignment is None
    assert stats["status"] == "no_solution"
    assert stats["backtracks"] > 0


def test_baseline_timeout():
    inst = make_small_instance()

    assignment, stats = solve(
        inst, time_limit=0
    )

    assert assignment is None
    assert stats["status"] == "timeout"


def test_baseline_determinism():
    inst = make_small_instance()

    first, first_stats = solve(inst)
    second, second_stats = solve(inst)

    assert first == second

    for key in [
        "nodes",
        "backtracks",
        "max_depth",
        "peak_domain_entries"
    ]:
        assert first_stats[key] == second_stats[key]


def test_baseline_statistics():
    inst = make_small_instance()

    assignment, stats = solve(inst)

    expected_keys = {
        "status",
        "time_s",
        "nodes",
        "backtracks",
        "max_depth",
        "peak_domain_entries"
    }

    assert set(stats) == expected_keys
    assert stats["nodes"] >= len(inst.sessions)
    assert stats["max_depth"] == len(inst.sessions)
    assert stats["time_s"] >= 0
    assert stats["peak_domain_entries"] > 0


def test_empty_instance():
    inst = Instance(
        name="Empty synthetic instance",
        synthetic=True
    )

    assignment, stats = solve(inst)

    assert assignment == {}
    assert stats["status"] == "solved"


def test_unimplemented_heuristics():
    inst = make_small_instance()

    with pytest.raises(NotImplementedError):
        solve(inst, ac3="pre")

    with pytest.raises(NotImplementedError):
        solve(inst, ac3="mac")


def test_baseline_30_sessions():
    inst = Instance(
        name="Temporary synthetic 30",
        days=5,
        slots=[0, 1, 2, 3, 5, 6, 7],
        rooms=[
            Room(f"R{i}", 40, "lecture")
            for i in range(1, 4)
        ],
        sessions=[
            Session(
                f"S{i:03}",
                f"Course-{i % 10}",
                "G1",
                f"I{i % 6}",
                (f"Section-{i % 5}",),
                30
            )
            for i in range(30)
        ],
        synthetic=True
    )

    assignment, stats = solve(
        inst, time_limit=5
    )

    print("\n30-session baseline:", stats)

    assert stats["status"] in {
        "solved", "timeout"
    }

    if stats["status"] == "solved":
        assert len(assignment) == 30
        assert hard_violations(inst, assignment) == []
    else:
        assert assignment is None