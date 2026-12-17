import json

import pytest

from ttsched.csp_solver import solve
from ttsched.dataset_io import example_dataset, to_instance
from ttsched.display import export_report, timetable_summary
from ttsched.repair import repair_violations, restriction_violations


@pytest.fixture
def scenario():
    inst = to_instance(example_dataset())
    assignment = {"S001": (0, 2, "R101"), "S002": (0, 0, "LAB01")}
    restrictions = [{"type": "room_unavailable", "room": "R101", "day": 0, "slot": 2}]
    return inst, assignment, restrictions


@pytest.mark.parametrize("options", [{}, {"mrv": True}, {"mrv": True, "degree": True, "lcv": True, "fc": True}, {"fc": True, "ac3": "mac"}])
def test_scratch_solver_honours_disruption(scenario, options):
    inst, original, restrictions = scenario
    assert repair_violations(inst, original, restrictions)
    assignment, stats = solve(
        inst, time_limit=3,
        value_filter=lambda session, value: not restriction_violations(
            session, value, restrictions
        ),
        **options
    )
    assert stats["status"] == "solved"
    assert assignment is not None
    assert not repair_violations(inst, assignment, restrictions)


def test_scratch_solver_rejects_impossible_filter(scenario):
    inst, _, _ = scenario
    assignment, stats = solve(
        inst, mrv=True, fc=True,
        value_filter=lambda session, value: False
    )
    assert assignment is None
    assert stats["status"] == "no_solution"


def test_report_and_summary_honour_restrictions(scenario):
    inst, original, restrictions = scenario
    assert timetable_summary(inst, original)["valid"]
    summary = timetable_summary(inst, original, restrictions=restrictions)
    report = json.loads(export_report(
        inst, original, "Repair", {"restrictions": restrictions}
    ))
    assert not summary["valid"]
    assert summary["hard_violations"] == 1
    assert report["summary"]["valid"] is False
    assert report["summary"]["hard_violations"] == 1


def test_feasible_bottleneck_exposes_ordering_cost():
    from ttsched.bottleneck_experiment import make_bottleneck
    from ttsched.constraints import hard_violations

    inst = make_bottleneck()
    baseline, baseline_stats = solve(inst)
    improved, improved_stats = solve(inst, mrv=True, degree=True, lcv=True, fc=True)
    assert baseline is not None and improved is not None
    assert not hard_violations(inst, baseline)
    assert not hard_violations(inst, improved)
    assert baseline["S5"] == improved["S5"] == (0, 0, "R1")
    assert baseline_stats["backtracks"] > improved_stats["backtracks"]
