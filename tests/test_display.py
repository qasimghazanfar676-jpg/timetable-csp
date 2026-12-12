import csv
import io
import json

import pytest

from ttsched.model import Room, Session, Instance
from ttsched.display import (
    get_filter_options,
    assignment_rows,
    build_weekly_grid,
    timetable_summary,
    penalty_rows,
    export_csv,
    export_json,
    export_report
)


@pytest.fixture
def instance():

    return Instance(
        name="Display test",
        days=5,
        slots=[0, 1, 2, 3, 5, 6, 7],
        rooms=[
            Room("R1", 40, "lecture"),
            Room("R2", 40, "lecture")
        ],
        sessions=[
            Session(
                "S1", "Course A", "G1",
                "I1", ("A",), 30, 2
            ),
            Session(
                "S2", "Course B", "G1",
                "I2", ("B",), 30
            )
        ],
        synthetic=True
    )


@pytest.fixture
def assignment():

    return {
        "S1": (0, 0, "R1"),
        "S2": (0, 0, "R2")
    }


def test_filter_options(instance):

    options = get_filter_options(instance)

    assert options["sections"] == ["A", "B"]
    assert options["instructors"] == ["I1", "I2"]
    assert options["rooms"] == ["R1", "R2"]


def test_assignment_rows(
    instance, assignment
):

    rows = assignment_rows(
        instance, assignment
    )

    assert len(rows) == 2

    assert rows[0]["day"] == "Monday"

    assert rows[0]["duration"] == 2


@pytest.mark.parametrize(
    "filters",
    [
        {"section": "A"},
        {"instructor": "I1"},
        {"room": "R1"}
    ]
)
def test_filtering(
    instance,
    assignment,
    filters
):

    rows = assignment_rows(
        instance,
        assignment,
        **filters
    )

    assert len(rows) == 1

    assert rows[0]["session_id"] == "S1"


def test_weekly_grid(
    instance, assignment
):

    grid = build_weekly_grid(
        instance,
        assignment
    )

    assert len(grid) == 8

    assert "Course A" in grid[0]["Monday"]

    assert "Course B" in grid[0]["Monday"]

    assert "Course A" in grid[1]["Monday"]

    assert "(cont.)" in grid[1]["Monday"]


def test_break_display(
    instance, assignment
):

    grid = build_weekly_grid(
        instance,
        assignment
    )

    assert grid[4]["Monday"] == "BREAK"

    assert grid[4]["Friday"] == "BREAK"


def test_valid_summary(
    instance, assignment
):

    summary = timetable_summary(
        instance,
        assignment
    )

    assert summary["valid"] is True

    assert summary["hard_violations"] == 0

    assert summary["assigned_sessions"] == 2


def test_incomplete_summary(
    instance, assignment
):

    assignment.pop("S2")

    summary = timetable_summary(
        instance,
        assignment
    )

    assert summary["valid"] is False

    assert summary["missing_sessions"] == ["S2"]


def test_invalid_summary(
    instance, assignment
):

    assignment["S2"] = (0, 0, "R1")

    summary = timetable_summary(
        instance,
        assignment
    )

    assert summary["valid"] is False

    assert summary["hard_violations"] > 0


def test_penalty_breakdown(
    instance, assignment
):

    summary = timetable_summary(
        instance, assignment
    )

    rows = penalty_rows(summary)

    assert len(rows) == 5

    assert sum(
        row["Penalty"]
        for row in rows
    ) == summary["soft_penalty"]


def test_csv_export(
    instance, assignment
):

    content = export_csv(
        instance,
        assignment
    )

    rows = list(
        csv.DictReader(
            io.StringIO(content)
        )
    )

    assert len(rows) == 2

    assert rows[0]["session_id"] == "S1"

    assert rows[0]["room"] == "R1"


def test_json_export(assignment):

    loaded = json.loads(
        export_json(assignment)
    )

    assert loaded["S1"] == [0, 0, "R1"]

    assert loaded["S2"] == [0, 0, "R2"]


def test_report_export(
    instance, assignment
):

    content = export_report(
        instance,
        assignment,
        "baseline",
        {"time_s": 0.1}
    )

    report = json.loads(content)

    assert report["algorithm"] == "baseline"

    assert report["summary"]["valid"] is True

    assert report["statistics"]["time_s"] == 0.1