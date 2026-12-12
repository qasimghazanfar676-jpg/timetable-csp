import json

import pytest

from ttsched.preferences import normalize_weights

from ttsched.constraints import (
    DEFAULT_WEIGHTS,
    soft_penalty,
    hard_violations
)

from ttsched.dataset_io import (
    example_dataset,
    to_instance
)

from ttsched.ga import run_ga, _hard_weight

from ttsched.display import (
    timetable_summary,
    penalty_rows,
    export_report
)


def test_default_weights():

    assert normalize_weights() == DEFAULT_WEIGHTS


def test_partial_custom_weights():

    weights = normalize_weights({
        "student_gaps": 10
    })

    assert weights["student_gaps"] == 10

    assert weights["instructor_gaps"] == 2

    assert DEFAULT_WEIGHTS["student_gaps"] == 3


@pytest.mark.parametrize(
    "weights",
    [
        {"student_gaps": -1},
        {"student_gaps": float("inf")},
        {"student_gaps": float("nan")},
        {"student_gaps": "high"},
        {"unknown": 5}
    ]
)
def test_invalid_weights(weights):

    with pytest.raises(ValueError):

        normalize_weights(weights)


def test_custom_hard_weight():

    inst = to_instance(example_dataset())

    weights = {
        key: 10
        for key in DEFAULT_WEIGHTS
    }

    assert _hard_weight(
        inst, weights=weights
    ) > _hard_weight(inst)


def test_ga_custom_weights():

    inst = to_instance(example_dataset())

    weights = {
        "student_gaps": 10,
        "instructor_gaps": 5,
        "early_classes": 8,
        "late_classes": 0,
        "course_distribution": 3
    }

    assignment, stats = run_ga(
        inst,
        pop_size=20,
        generations=30,
        seed=42,
        weights=weights
    )

    expected, _ = soft_penalty(
        inst,
        assignment,
        weights=weights
    )

    assert stats["soft_penalty"] == expected

    assert stats["hard_violations"] == len(
        hard_violations(inst, assignment)
    )


def test_ga_zero_weights():

    inst = to_instance(example_dataset())

    weights = {
        key: 0
        for key in DEFAULT_WEIGHTS
    }

    assignment, stats = run_ga(
        inst,
        pop_size=20,
        generations=20,
        seed=42,
        weights=weights
    )

    assert stats["soft_penalty"] == 0

    assert stats["hard_weight"] > 0


def test_weighted_display():

    inst = to_instance(example_dataset())

    assignment = {
        "S001": (0, 2, "R101"),
        "S002": (0, 0, "LAB01")
    }

    weights = {
        "early_classes": 10
    }

    summary = timetable_summary(
        inst,
        assignment,
        weights=weights
    )

    assert summary["soft_penalty"] == 10

    assert summary["weights"]["early_classes"] == 10

    rows = penalty_rows(summary)

    assert sum(
        row["Penalty"]
        for row in rows
    ) == summary["soft_penalty"]


def test_export_custom_weights():

    inst = to_instance(example_dataset())

    assignment = {
        "S001": (0, 2, "R101"),
        "S002": (0, 0, "LAB01")
    }

    content = export_report(
        inst,
        assignment,
        "baseline",
        {},
        weights={"early_classes": 10}
    )

    report = json.loads(content)

    assert report["summary"]["weights"][
        "early_classes"
    ] == 10

    assert report["summary"]["soft_penalty"] == 10


def test_default_display_compatibility():

    inst = to_instance(example_dataset())

    assignment = {
        "S001": (0, 2, "R101"),
        "S002": (0, 0, "LAB01")
    }

    summary = timetable_summary(
        inst, assignment
    )

    assert summary["soft_penalty"] == 1

    assert summary["weights"] == DEFAULT_WEIGHTS


def test_ga_continues_after_feasibility():

    data = example_dataset()

    data["days"] = 1
    data["slots"] = [0]
    data["sessions"] = [data["sessions"][0]]
    data["instructor_unavailable"] = {}

    inst = to_instance(data)

    assignment, stats = run_ga(
        inst,
        pop_size=5,
        generations=3,
        seed=42
    )

    assert stats["success"] is True

    assert stats["soft_penalty"] > 0

    assert stats["generations_run"] == 3