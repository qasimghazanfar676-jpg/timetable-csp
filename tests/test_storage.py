import json

import pytest

from ttsched.dataset_io import (
    example_dataset,
    to_instance
)

from ttsched.constraints import DEFAULT_WEIGHTS

from ttsched.storage import (
    init_storage,
    save_timetable,
    list_timetables,
    load_timetable,
    rename_timetable,
    delete_timetable,
    make_payload,
    restore_payload,
    export_backup,
    import_backup,
    evaluate_result
)

from ttsched.repair import repair_timetable


@pytest.fixture
def db(tmp_path):

    from ttsched.auth import init_auth
    from ttsched.storage import connect

    db_path = tmp_path / "test_timetables.db"

    init_auth(db_path)

    with connect(db_path) as connection:

        connection.execute(
            """
            INSERT INTO users (
                id,
                username,
                full_name,
                password_hash,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                "test-owner",
                "test_owner",
                "Test Owner",
                b"unused-test-hash",
                "2026-01-01"
            )
        )

    return db_path


@pytest.fixture
def result():

    return {
        "instance": to_instance(
            example_dataset()
        ),
        "assignment": {
            "S001": (0, 2, "R101"),
            "S002": (0, 0, "LAB01")
        },
        "method": "Improved CSP",
        "stats": {"time_s": 0.01},
        "weights": DEFAULT_WEIGHTS.copy(),
        "timetable_name": "Test timetable",
        "dataset_source": "Active custom dataset"
    }


def test_database_creation(db):

    init_storage(db)

    assert db.exists()


def test_empty_database(db):

    assert list_timetables(
        db_path=db
    , owner_id="test-owner") == []


def test_save_timetable(db, result):

    tid = save_timetable(
        "BS AI timetable",
        result,
        db_path=db
    , owner_id="test-owner")

    rows = list_timetables(db_path=db, owner_id="test-owner")

    assert len(rows) == 1

    assert rows[0]["id"] == tid

    assert rows[0]["name"] == "BS AI timetable"


def test_load_timetable(db, result):

    tid = save_timetable(
        "Test timetable",
        result,
        db_path=db
    , owner_id="test-owner")

    restored = load_timetable(
        tid, db_path=db
    , owner_id="test-owner")

    assert restored["assignment"] == result[
        "assignment"
    ]

    assert restored["instance"].name == result[
        "instance"
    ].name

    assert restored["weights"] == result["weights"]

    assert restored["method"] == result["method"]


def test_multiple_timetables(db, result):

    first = save_timetable(
        "First", result, db_path=db
    , owner_id="test-owner")

    second = save_timetable(
        "Second", result, db_path=db
    , owner_id="test-owner")

    assert first != second

    assert len(
        list_timetables(db_path=db, owner_id="test-owner")
    ) == 2


def test_search(db, result):

    save_timetable(
        "BS AI",
        result,
        db_path=db
    , owner_id="test-owner")

    save_timetable(
        "BS CS",
        result,
        db_path=db
    , owner_id="test-owner")

    rows = list_timetables(
        "BS AI", db_path=db
    , owner_id="test-owner")

    assert len(rows) == 1

    assert rows[0]["name"] == "BS AI"


def test_rename(db, result):

    tid = save_timetable(
        "Old name",
        result,
        db_path=db
    , owner_id="test-owner")

    assert rename_timetable(
        tid,
        "New name",
        db_path=db
    , owner_id="test-owner")

    restored = load_timetable(
        tid,
        db_path=db
    , owner_id="test-owner")

    assert restored["timetable_name"] == "New name"


def test_delete(db, result):

    tid = save_timetable(
        "Delete example",
        result,
        db_path=db
    , owner_id="test-owner")

    assert delete_timetable(
        tid,
        db_path=db
    , owner_id="test-owner")

    assert list_timetables(
        db_path=db
    , owner_id="test-owner") == []


def test_unknown_timetable(db):

    with pytest.raises(KeyError):

        load_timetable(
            "unknown",
            db_path=db
        , owner_id="test-owner")


def test_empty_name(db, result):

    with pytest.raises(ValueError):

        save_timetable(
            "   ",
            result,
            db_path=db
        , owner_id="test-owner")


def test_version_creation(db, result):

    parent = save_timetable(
        "Original",
        result,
        db_path=db
    , owner_id="test-owner")

    child = save_timetable(
        "Repaired",
        result,
        parent_id=parent,
        db_path=db
    , owner_id="test-owner")

    first = load_timetable(
        parent, db_path=db
    , owner_id="test-owner")

    second = load_timetable(
        child, db_path=db
    , owner_id="test-owner")

    assert first["version"] == 1

    assert second["version"] == 2

    assert second["parent_id"] == parent


def test_delete_parent_preserves_child(db, result):

    parent = save_timetable(
        "Parent",
        result,
        db_path=db
    , owner_id="test-owner")

    child = save_timetable(
        "Child",
        result,
        parent_id=parent,
        db_path=db
    , owner_id="test-owner")

    delete_timetable(
        parent, db_path=db
    , owner_id="test-owner")

    restored = load_timetable(
        child, db_path=db
    , owner_id="test-owner")

    assert restored["version"] == 2

    assert restored["parent_id"] is None


def test_payload_roundtrip(result):

    payload = make_payload(result)

    restored = restore_payload(
        json.loads(json.dumps(payload))
    )

    assert restored["assignment"] == result[
        "assignment"
    ]

    assert len(restored["instance"].sessions) == 2


def test_backup_roundtrip(db, result):

    backup = export_backup(result)

    tid = import_backup(
        backup.encode("utf-8"),
        db_path=db
    , owner_id="test-owner")

    restored = load_timetable(
        tid, db_path=db
    , owner_id="test-owner")

    assert restored["assignment"] == result[
        "assignment"
    ]

    assert restored["timetable_name"] == result[
        "timetable_name"
    ]


def test_invalid_assignment_rejected(result):

    payload = make_payload(result)

    payload["assignment"]["S001"] = [
        100, 0, "R101"
    ]

    with pytest.raises(ValueError):

        restore_payload(payload)


def test_unknown_session_rejected(result):

    payload = make_payload(result)

    payload["assignment"]["unknown"] = [
        0, 0, "R101"
    ]

    with pytest.raises(ValueError):

        restore_payload(payload)


def test_custom_weights_preserved(db, result):

    result["weights"]["student_gaps"] = 10

    tid = save_timetable(
        "Weighted timetable",
        result,
        db_path=db
    , owner_id="test-owner")

    restored = load_timetable(
        tid, db_path=db
    , owner_id="test-owner")

    assert restored["weights"]["student_gaps"] == 10


def test_validity_recalculated(db, result):

    result["assignment"].pop("S001")

    tid = save_timetable(
        "Incomplete",
        result,
        db_path=db
    , owner_id="test-owner")

    rows = list_timetables(db_path=db, owner_id="test-owner")

    assert rows[0]["id"] == tid

    assert rows[0]["valid"] == 0


def test_repair_saved_timetable(db, result):

    parent = save_timetable(
        "Original",
        result,
        db_path=db
    , owner_id="test-owner")

    active = load_timetable(
        parent, db_path=db
    , owner_id="test-owner")

    restrictions = [{
        "type": "instructor_unavailable",
        "instructor": "Instructor A",
        "day": 0,
        "slot": 2
    }]

    repaired, stats = repair_timetable(
        active["instance"],
        active["assignment"],
        restrictions=restrictions
    )

    updated = {
        **active,
        "assignment": repaired,
        "method": "Timetable Repair",
        "stats": stats
    }

    child = save_timetable(
        "Repaired",
        updated,
        parent_id=parent,
        db_path=db
    , owner_id="test-owner")

    original = load_timetable(
        parent, db_path=db
    , owner_id="test-owner")

    restored = load_timetable(
        child, db_path=db
    , owner_id="test-owner")

    assert original["assignment"] == result[
        "assignment"
    ]

    assert restored["assignment"] != original[
        "assignment"
    ]

    assert restored["stats"]["restrictions"] == restrictions

    assert evaluate_result(restored)["valid"]


def test_database_persistence(db, result):

    tid = save_timetable(
        "Persistent timetable",
        result,
        db_path=db
    , owner_id="test-owner")

    init_storage(db)

    restored = load_timetable(
        tid, db_path=db
    , owner_id="test-owner")

    assert restored["timetable_name"] == (
        "Persistent timetable"
    )