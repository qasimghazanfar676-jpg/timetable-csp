import pytest

from ttsched.model import Room, Session, Instance

from ttsched.generator import make_instance

from ttsched.constraints import (
    hard_violations,
    soft_penalty
)

from ttsched.ga import (
    run_ga,
    _build_domains,
    _count_hard_conflicts,
    _hard_weight
)


def tiny_instance():

    return Instance(
        name="Tiny GA test",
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


def test_ga_complete_assignment():

    inst = make_instance(10, seed=42)

    assignment, stats = run_ga(
        inst,
        pop_size=20,
        generations=20,
        seed=42
    )

    assert set(assignment) == {
        s.id for s in inst.sessions
    }

    assert stats["hard_violations"] == len(
        hard_violations(inst, assignment)
    )


def test_ga_soft_penalty():

    inst = tiny_instance()

    assignment, stats = run_ga(
        inst,
        pop_size=20,
        generations=20,
        seed=42
    )

    total, breakdown = soft_penalty(
        inst, assignment
    )

    assert stats["soft_penalty"] == total

    assert stats["soft_breakdown"] == breakdown


def test_ga_determinism():

    inst = make_instance(10, seed=42)

    options = {
        "pop_size": 20,
        "generations": 20,
        "seed": 42
    }

    first, first_stats = run_ga(
        inst, **options
    )

    second, second_stats = run_ga(
        inst, **options
    )

    assert first == second

    for key in [
        "hard_violations",
        "soft_penalty",
        "fitness",
        "fitness_history",
        "generations_run",
        "evaluations"
    ]:

        assert first_stats[key] == second_stats[key]


def test_ga_elitism():

    inst = make_instance(10, seed=42)

    assignment, stats = run_ga(
        inst,
        pop_size=20,
        generations=30,
        seed=42
    )

    history = stats["fitness_history"]

    assert len(history) >= 1

    assert all(
        later <= earlier
        for earlier, later in zip(
            history, history[1:]
        )
    )


def test_ga_impossible():

    inst = make_instance(
        2, seed=42, solvable=False
    )

    assignment, stats = run_ga(
        inst,
        pop_size=10,
        generations=10,
        seed=42
    )

    assert len(assignment) == 2

    assert stats["success"] is False

    assert stats["hard_violations"] > 0


def test_ga_timeout():

    inst = make_instance(10, seed=42)

    assignment, stats = run_ga(
        inst,
        pop_size=20,
        generations=100,
        seed=42,
        time_limit=0
    )

    assert stats["timed_out"] is True

    assert len(assignment) == 10

    assert stats["generations_run"] == 0


def test_ga_zero_generations():

    inst = tiny_instance()

    assignment, stats = run_ga(
        inst,
        pop_size=10,
        generations=0,
        seed=42
    )

    assert stats["generations_run"] == 0

    assert stats["evaluations"] == 10

    assert len(stats["fitness_history"]) == 1


def test_ga_empty_instance():

    inst = Instance(
        name="Empty synthetic instance",
        synthetic=True
    )

    assignment, stats = run_ga(
        inst,
        pop_size=5,
        generations=5,
        seed=42
    )

    assert assignment == {}

    assert stats["success"] is True

    assert stats["fitness"] == 0


def test_ga_trivial_solvable():

    inst = Instance(
        name="Trivial synthetic instance",
        days=1,
        slots=[0],
        rooms=[
            Room("R1", 40, "lecture")
        ],
        sessions=[
            Session(
                "S1", "Course A", "G1",
                "I1", ("A",), 30
            )
        ],
        synthetic=True
    )

    assignment, stats = run_ga(
        inst,
        pop_size=5,
        generations=5,
        seed=42
    )

    assert stats["success"] is True

    assert hard_violations(
        inst, assignment
    ) == []


def test_ga_optimized_conflict_count():

    inst = tiny_instance()

    inst.sessions[0].duration = 2

    domains, costs = _build_domains(inst)

    chromosome = (
        (0, 0, "R1"),
        (0, 1, "R1"),
        (0, 1, "R1")
    )

    assignment = dict(
        zip(
            [s.id for s in inst.sessions],
            chromosome
        )
    )

    optimized = _count_hard_conflicts(
        inst.sessions,
        chromosome,
        costs
    )

    reference = len(
        hard_violations(inst, assignment)
    )

    assert optimized == reference

    assert optimized > 0


def test_ga_hard_weight():

    inst = tiny_instance()

    assignment = {
        "S1": (0, 0, "R1"),
        "S2": (0, 2, "R1"),
        "S3": (0, 2, "R2")
    }

    soft, _ = soft_penalty(
        inst, assignment
    )

    assert _hard_weight(inst) > soft


@pytest.mark.parametrize(
    "options",
    [
        {"pop_size": 1},
        {"generations": -1},
        {"crossover_rate": 1.5},
        {"mutation_rate": -0.1},
        {"time_limit": -1}
    ]
)
def test_ga_invalid_parameters(options):

    inst = tiny_instance()

    with pytest.raises(ValueError):

        run_ga(inst, **options)