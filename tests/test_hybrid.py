import pytest

from ttsched.model import load_instance

from ttsched.generator import make_instance

from ttsched.dataset_io import (
    example_dataset,
    to_instance
)

from ttsched.constraints import (
    DEFAULT_WEIGHTS,
    hard_violations,
    soft_penalty
)

from ttsched.hybrid import run_hybrid


def test_hybrid_valid_assignment():

    inst = make_instance(10, seed=42)

    assignment, stats = run_hybrid(
        inst,
        pop_size=10,
        generations=10,
        seed=42
    )

    assert stats["success"] is True

    assert len(assignment) == 10

    assert hard_violations(inst, assignment) == []


def test_hybrid_never_worsens():

    inst = make_instance(10, seed=42)

    assignment, stats = run_hybrid(
        inst,
        pop_size=10,
        generations=20
    )

    assert stats["soft_penalty"] <= stats[
        "initial_soft_penalty"
    ]


def test_hybrid_score_verification():

    inst = make_instance(10, seed=42)

    assignment, stats = run_hybrid(
        inst,
        pop_size=10,
        generations=10
    )

    score, breakdown = soft_penalty(
        inst, assignment
    )

    assert stats["soft_penalty"] == score

    assert stats["soft_breakdown"] == breakdown


def test_hybrid_custom_weights():

    inst = to_instance(example_dataset())

    weights = {
        "student_gaps": 10,
        "instructor_gaps": 8,
        "early_classes": 5
    }

    assignment, stats = run_hybrid(
        inst,
        pop_size=10,
        generations=20,
        weights=weights
    )

    score, _ = soft_penalty(
        inst,
        assignment,
        weights=weights
    )

    assert stats["soft_penalty"] == score

    assert stats["weights"]["student_gaps"] == 10

    assert hard_violations(inst, assignment) == []


def test_hybrid_zero_weights():

    inst = to_instance(example_dataset())

    weights = {
        key: 0
        for key in DEFAULT_WEIGHTS
    }

    assignment, stats = run_hybrid(
        inst,
        pop_size=10,
        generations=10,
        weights=weights
    )

    assert stats["soft_penalty"] == 0

    assert stats["generations_run"] == 0

    assert stats["success"] is True


def test_hybrid_determinism():

    inst = make_instance(10, seed=42)

    options = {
        "pop_size": 10,
        "generations": 10,
        "seed": 42,
        "time_limit": None
    }

    first, first_stats = run_hybrid(
        inst, **options
    )

    second, second_stats = run_hybrid(
        inst, **options
    )

    assert first == second

    assert first_stats["soft_history"] == second_stats[
        "soft_history"
    ]

    assert first_stats["evaluations"] == second_stats[
        "evaluations"
    ]


def test_hybrid_monotonic_convergence():

    inst = make_instance(10, seed=42)

    assignment, stats = run_hybrid(
        inst,
        pop_size=10,
        generations=20
    )

    history = stats["soft_history"]

    assert all(
        later <= earlier
        for earlier, later in zip(
            history, history[1:]
        )
    )

    assert all(
        value == 0
        for value in stats["hard_history"]
    )


def test_hybrid_impossible():

    inst = make_instance(
        2,
        seed=42,
        solvable=False
    )

    assignment, stats = run_hybrid(
        inst,
        pop_size=5,
        generations=5,
        time_limit=2
    )

    assert assignment is None

    assert stats["success"] is False

    assert stats["status"] == "no_solution"


def test_hybrid_timeout():

    inst = make_instance(10, seed=42)

    assignment, stats = run_hybrid(
        inst,
        time_limit=0
    )

    assert assignment is None

    assert stats["timed_out"] is True

    assert stats["success"] is False


def test_hybrid_zero_generations():

    inst = make_instance(10, seed=42)

    assignment, stats = run_hybrid(
        inst,
        generations=0
    )

    assert stats["success"] is True

    assert stats["generations_run"] == 0

    assert stats["evaluations"] == 1

    assert stats["initial_soft_penalty"] == stats[
        "soft_penalty"
    ]


def test_hybrid_real_dataset():

    inst = load_instance(
        "data/real_instance.json"
    )

    assignment, stats = run_hybrid(
        inst,
        pop_size=10,
        generations=5,
        seed=42
    )

    assert stats["success"] is True

    assert len(assignment) == 41

    assert hard_violations(inst, assignment) == []

    assert stats["soft_penalty"] <= stats[
        "initial_soft_penalty"
    ]


def test_hybrid_preserves_feasibility_on_timeout(
    monkeypatch
):

    import ttsched.hybrid as hybrid

    inst = to_instance(example_dataset())

    initial = {
        "S001": (0, 2, "R101"),
        "S002": (0, 0, "LAB01")
    }

    def fake_solve(*args, **kwargs):

        return initial.copy(), {
            "status": "solved"
        }

    monkeypatch.setattr(
        hybrid, "solve", fake_solve
    )

    assignment, stats = run_hybrid(
        inst,
        time_limit=0
    )

    assert assignment == initial

    assert stats["success"] is True

    assert stats["timed_out"] is True

    assert stats["hard_violations"] == 0


@pytest.mark.parametrize(
    "options",
    [
        {"pop_size": 1},
        {"generations": -1},
        {"crossover_rate": 1.5},
        {"mutation_rate": -0.1},
        {"csp_fraction": 0},
        {"time_limit": -1}
    ]
)
def test_hybrid_invalid_parameters(options):

    inst = to_instance(example_dataset())

    with pytest.raises(ValueError):

        run_hybrid(inst, **options)