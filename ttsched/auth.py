import re
import uuid
import bcrypt

from datetime import datetime, timezone

from ttsched.storage import (
    connect,
    DEFAULT_DB
)


USERNAME_PATTERN = re.compile(
    r"^[a-zA-Z0-9_]{3,30}$"
)

DUMMY_HASH = bcrypt.hashpw(
    b"dummy-password",
    bcrypt.gensalt(rounds=12)
)


def init_auth(db_path=DEFAULT_DB):

    with connect(db_path) as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                username TEXT NOT NULL COLLATE NOCASE UNIQUE,
                full_name TEXT NOT NULL,
                password_hash BLOB NOT NULL,
                created_at TEXT NOT NULL
            )
        """)


def validate_username(username):

    if not isinstance(username, str):

        raise ValueError("Invalid username.")

    username = username.strip().lower()

    if not USERNAME_PATTERN.fullmatch(username):

        raise ValueError(
            "Username must contain 3-30 letters, "
            "numbers or underscores."
        )

    return username


def validate_password(password):

    if not isinstance(password, str):

        raise ValueError("Invalid password.")

    if len(password) < 8:

        raise ValueError(
            "Password must contain at least 8 characters."
        )

    if len(password.encode("utf-8")) > 72:

        raise ValueError(
            "Password cannot exceed 72 UTF-8 bytes."
        )


def register_user(
    username,
    full_name,
    password,
    db_path=DEFAULT_DB
):

    username = validate_username(username)

    validate_password(password)

    if not isinstance(full_name, str):

        raise ValueError("Invalid full name.")

    full_name = full_name.strip()

    if not full_name or len(full_name) > 100:

        raise ValueError(
            "Full name must contain 1-100 characters."
        )

    init_auth(db_path)

    password_hash = bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt(rounds=12)
    )

    user_id = uuid.uuid4().hex

    created_at = datetime.now(
        timezone.utc
    ).isoformat()

    import sqlite3

    try:

        with connect(db_path) as connection:

            connection.execute("""
                INSERT INTO users (
                    id,
                    username,
                    full_name,
                    password_hash,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                user_id,
                username,
                full_name,
                password_hash,
                created_at
            ))

    except sqlite3.IntegrityError:

        raise ValueError(
            "Username is already registered."
        ) from None

    return user_id


def authenticate_user(
    username,
    password,
    db_path=DEFAULT_DB
):

    if (
        not isinstance(username, str)
        or not isinstance(password, str)
    ):

        return None

    if len(password.encode("utf-8")) > 72:

        return None

    username = username.strip().lower()

    init_auth(db_path)

    with connect(db_path) as connection:

        row = connection.execute("""
            SELECT
                id,
                username,
                full_name,
                password_hash
            FROM users
            WHERE username = ?
        """, (
            username,
        )).fetchone()

    password_hash = (
        row["password_hash"]
        if row is not None
        else DUMMY_HASH
    )

    valid_password = bcrypt.checkpw(
        password.encode("utf-8"),
        password_hash
    )

    if row is None or not valid_password:

        return None

    return {
        "id": row["id"],
        "username": row["username"],
        "full_name": row["full_name"]
    }


def get_user(
    user_id,
    db_path=DEFAULT_DB
):

    init_auth(db_path)

    with connect(db_path) as connection:

        row = connection.execute("""
            SELECT
                id,
                username,
                full_name,
                created_at
            FROM users
            WHERE id = ?
        """, (
            user_id,
        )).fetchone()

    return dict(row) if row else None