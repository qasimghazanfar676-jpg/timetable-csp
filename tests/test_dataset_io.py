import copy

import pytest

from ttsched.dataset_io import (
    example_dataset,
    validate_dataset,
    dataset_json,
    to_instance,
    dataset_tables,
    tables_to_dataset,
    import_dataset,
    export_excel,
    export_csv_bundle
)

from ttsched.csp_solver import solve
from ttsched.constraints import hard_violations


def test_example_dataset():

    data = example_dataset()

    assert validate_dataset(data) == []


def test_instance_conversion():

    inst = to_instance(example_dataset())

    assert len(inst.sessions) == 2
    assert len(inst.rooms) == 2
    assert inst.days == 5


def test_missing_field():

    data = example_dataset()

    del data["rooms"]

    assert validate_dataset(data)


def test_duplicate_room():

    data = example_dataset()

    data["rooms"].append(
        copy.deepcopy(data["rooms"][0])
    )

    assert any(
        "Duplicate room" in error
        for error in validate_dataset(data)
    )


def test_duplicate_session():

    data = example_dataset()

    data["sessions"].append(
        copy.deepcopy(data["sessions"][0])
    )

    assert any(
        "Duplicate session" in error
        for error in validate_dataset(data)
    )


def test_invalid_capacity():

    data = example_dataset()

    data["rooms"][0]["capacity"] = -10

    assert validate_dataset(data)


def test_invalid_duration():

    data = example_dataset()

    data["sessions"][0]["duration"] = 0

    assert validate_dataset(data)


def test_duration_cannot_fit():

    data = example_dataset()

    data["sessions"][0]["duration"] = 20

    assert validate_dataset(data)


def test_invalid_day():

    data = example_dataset()

    data["days"] = 10

    assert validate_dataset(data)


def test_duplicate_slots():

    data = example_dataset()

    data["slots"] = [0, 0, 1]

    assert validate_dataset(data)


def test_unknown_instructor():

    data = example_dataset()

    data["instructor_unavailable"] = {
        "Unknown": [[0, 0]]
    }

    assert validate_dataset(data)


def test_invalid_unavailable_period():

    data = example_dataset()

    data["instructor_unavailable"] = {
        "Instructor A": [[20, 0]]
    }

    assert validate_dataset(data)


def test_json_roundtrip():

    data = example_dataset()

    loaded = import_dataset(
        "test.json",
        dataset_json(data).encode("utf-8")
    )

    assert loaded == data


def test_excel_roundtrip():

    data = example_dataset()

    loaded = import_dataset(
        "test.xlsx",
        export_excel(data)
    )

    assert loaded == data


def test_csv_roundtrip():

    data = example_dataset()

    loaded = import_dataset(
        "test.zip",
        export_csv_bundle(data)
    )

    assert loaded == data


def test_table_conversion():

    data = example_dataset()

    loaded = tables_to_dataset(
        dataset_tables(data)
    )

    assert loaded == data


def test_unsupported_format():

    with pytest.raises(ValueError):

        import_dataset(
            "test.txt",
            b"invalid"
        )


def test_custom_dataset_scheduling():

    inst = to_instance(
        example_dataset()
    )

    assignment, stats = solve(
        inst,
        mrv=True,
        degree=True,
        lcv=True,
        fc=True,
        time_limit=5
    )

    assert stats["status"] == "solved"

    assert len(assignment) == 2

    assert hard_violations(
        inst, assignment
    ) == []


def test_invalid_dataset_rejected():

    data = example_dataset()

    data["rooms"] = []

    with pytest.raises(ValueError):

        to_instance(data)


def test_joint_student_groups():

    data = example_dataset()

    data["sessions"][0]["sections"] = [
        "AI-A", "AI-B"
    ]

    loaded = import_dataset(
        "test.xlsx",
        export_excel(data)
    )

    assert loaded["sessions"][0]["sections"] == [
        "AI-A", "AI-B"
    ]