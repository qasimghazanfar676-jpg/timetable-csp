import pytest

from ttsched.auth import (
    register_user,
    authenticate_user,
    get_user
)

from ttsched.storage import (
    connect,
    init_storage,
    save_timetable,
    list_timetables,
    load_timetable,
    rename_timetable,
    delete_timetable,
    export_backup,
    import_backup
)

from ttsched.dataset_io import (
    example_dataset,
    to_instance
)


@pytest.fixture
def db(tmp_path):

    return tmp_path / "auth_test.db"


@pytest.fixture
def accounts(db):

    first = register_user(
        "user_a",
        "User A",
        "ExamplePassword123",
        db_path=db
    )

    second = register_user(
        "user_b",
        "User B",
        "AnotherPassword123",
        db_path=db
    )

    return first, second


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
        "stats": {},
        "timetable_name": "Private timetable"
    }


def test_registration(db):

    user_id = register_user(
        "example_user",
        "Example User",
        "StrongPassword123",
        db_path=db
    )

    user = get_user(
        user_id,
        db_path=db
    )

    assert user["username"] == "example_user"

    assert user["full_name"] == "Example User"

    assert "password_hash" not in user


def test_password_hashing(db):

    password = "ExamplePassword123"

    register_user(
        "testuser",
        "Test User",
        password,
        db_path=db
    )

    with connect(db) as connection:

        row = connection.execute(
            "SELECT password_hash FROM users"
        ).fetchone()

    assert row["password_hash"] != password.encode()

    assert row["password_hash"].startswith(b"$2b$")


def test_successful_login(db, accounts):

    user = authenticate_user(
        "user_a",
        "ExamplePassword123",
        db_path=db
    )

    assert user["id"] == accounts[0]


def test_wrong_password(db, accounts):

    assert authenticate_user(
        "user_a",
        "IncorrectPassword",
        db_path=db
    ) is None


def test_unknown_username(db):

    assert authenticate_user(
        "unknown",
        "ExamplePassword123",
        db_path=db
    ) is None


def test_duplicate_username(db, accounts):

    with pytest.raises(ValueError):

        register_user(
            "USER_A",
            "Duplicate User",
            "ExamplePassword123",
            db_path=db
        )


@pytest.mark.parametrize(
    "username",
    [
        "",
        "ab",
        "user name",
        "user@example.com"
    ]
)
def test_invalid_username(db, username):

    with pytest.raises(ValueError):

        register_user(
            username,
            "Example User",
            "ExamplePassword123",
            db_path=db
        )


@pytest.mark.parametrize(
    "password",
    [
        "",
        "1234567",
        "a" * 73
    ]
)
def test_invalid_password(db, password):

    with pytest.raises(ValueError):

        register_user(
            "example_user",
            "Example User",
            password,
            db_path=db
        )


def test_private_timetable_lists(
    db, accounts, result
):

    first, second = accounts

    save_timetable(
        "User A timetable",
        result,
        db_path=db,
        owner_id=first
    )

    save_timetable(
        "User B timetable",
        result,
        db_path=db,
        owner_id=second
    )

    first_rows = list_timetables(
        db_path=db,
        owner_id=first
    )

    second_rows = list_timetables(
        db_path=db,
        owner_id=second
    )

    assert len(first_rows) == 1

    assert len(second_rows) == 1

    assert first_rows[0]["name"] == "User A timetable"

    assert second_rows[0]["name"] == "User B timetable"


def test_unauthorized_load(
    db, accounts, result
):

    first, second = accounts

    tid = save_timetable(
        "Private",
        result,
        db_path=db,
        owner_id=first
    )

    with pytest.raises(KeyError):

        load_timetable(
            tid,
            db_path=db,
            owner_id=second
        )


def test_unauthorized_rename(
    db, accounts, result
):

    first, second = accounts

    tid = save_timetable(
        "Original name",
        result,
        db_path=db,
        owner_id=first
    )

    changed = rename_timetable(
        tid,
        "Unauthorized name",
        db_path=db,
        owner_id=second
    )

    assert changed is False

    restored = load_timetable(
        tid,
        db_path=db,
        owner_id=first
    )

    assert restored["timetable_name"] == "Original name"


def test_unauthorized_delete(
    db, accounts, result
):

    first, second = accounts

    tid = save_timetable(
        "Private",
        result,
        db_path=db,
        owner_id=first
    )

    deleted = delete_timetable(
        tid,
        db_path=db,
        owner_id=second
    )

    assert deleted is False

    assert len(
        list_timetables(
            db_path=db,
            owner_id=first
        )
    ) == 1


def test_unauthorized_parent_version(
    db, accounts, result
):

    first, second = accounts

    parent = save_timetable(
        "Original",
        result,
        db_path=db,
        owner_id=first
    )

    with pytest.raises(ValueError):

        save_timetable(
            "Unauthorized version",
            result,
            parent_id=parent,
            db_path=db,
            owner_id=second
        )


def test_private_search(
    db, accounts, result
):

    first, second = accounts

    save_timetable(
        "Confidential schedule",
        result,
        db_path=db,
        owner_id=first
    )

    rows = list_timetables(
        search="Confidential",
        db_path=db,
        owner_id=second
    )

    assert rows == []


def test_missing_owner_rejected(db):

    with pytest.raises(PermissionError):

        list_timetables(
            db_path=db,
            owner_id=None
        )


def test_unknown_owner_rejected(db):

    with pytest.raises(PermissionError):

        list_timetables(
            db_path=db,
            owner_id="unknown-account"
        )


def test_backup_import_ownership(
    db, accounts, result
):

    first, second = accounts

    original_id = save_timetable(
        "Original",
        result,
        db_path=db,
        owner_id=first
    )

    restored = load_timetable(
        original_id,
        db_path=db,
        owner_id=first
    )

    backup = export_backup(restored)

    imported_id = import_backup(
        backup.encode("utf-8"),
        db_path=db,
        owner_id=second
    )

    assert imported_id != original_id

    with pytest.raises(KeyError):

        load_timetable(
            imported_id,
            db_path=db,
            owner_id=first
        )

    imported = load_timetable(
        imported_id,
        db_path=db,
        owner_id=second
    )

    assert imported["assignment"] == restored[
        "assignment"
    ]


def test_legacy_records_hidden(
    db, accounts, result
):

    first, second = accounts

    tid = save_timetable(
        "Legacy timetable",
        result,
        db_path=db,
        owner_id=first
    )

    with connect(db) as connection:

        connection.execute(
            """
            UPDATE timetables
            SET owner_id = NULL
            WHERE id = ?
            """,
            (tid,)
        )

    assert list_timetables(
        db_path=db,
        owner_id=first
    ) == []

    assert list_timetables(
        db_path=db,
        owner_id=second
    ) == []


def test_migrate_existing_database(db):

    with connect(db) as connection:

        connection.execute("""
            CREATE TABLE timetables (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        connection.execute("""
            INSERT INTO timetables
            VALUES ('legacy-id', 'Legacy', '2026-01-01')
        """)

    init_storage(db)

    with connect(db) as connection:

        row = connection.execute("""
            SELECT id, name, owner_id
            FROM timetables
            WHERE id = 'legacy-id'
        """).fetchone()

    assert row["name"] == "Legacy"

    assert row["owner_id"] is None