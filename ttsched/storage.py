import json
import sqlite3
import uuid

from datetime import datetime, timezone
from pathlib import Path
from contextlib import contextmanager

from ttsched.dataset_io import to_instance
from ttsched.display import timetable_summary
from ttsched.preferences import normalize_weights
from ttsched.repair import (
    repair_violations,
    validate_restrictions
)


ROOT = Path(__file__).resolve().parent.parent

DEFAULT_DB = ROOT / "instance" / "timetables.db"


@contextmanager
def connect(db_path=DEFAULT_DB):

    path = Path(db_path)

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    connection = sqlite3.connect(
        str(path),
        timeout=10
    )

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA foreign_keys = ON")

    try:

        with connection:
            yield connection

    finally:

        connection.close()


def init_storage(db_path=DEFAULT_DB):

    from ttsched.auth import init_auth

    init_auth(db_path)

    with connect(db_path) as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS timetables (
                id TEXT PRIMARY KEY,
                owner_id TEXT REFERENCES users(id),
                name TEXT NOT NULL,
                dataset_name TEXT NOT NULL,
                created_at TEXT NOT NULL,
                algorithm TEXT NOT NULL,
                n_sessions INTEGER NOT NULL,
                valid INTEGER NOT NULL,
                hard_violations INTEGER NOT NULL,
                soft_penalty REAL NOT NULL,
                parent_id TEXT,
                version INTEGER NOT NULL DEFAULT 1,
                payload TEXT NOT NULL,
                FOREIGN KEY (parent_id)
                    REFERENCES timetables(id)
                    ON DELETE SET NULL
            )
        """)

        columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(timetables)"
            ).fetchall()
        }

        if "owner_id" not in columns:

            connection.execute(
                "ALTER TABLE timetables "
                "ADD COLUMN owner_id TEXT REFERENCES users(id)"
            )

        connection.execute(
            "CREATE INDEX IF NOT EXISTS "
            "idx_timetables_owner ON timetables(owner_id)"
        )

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_timetables_created
            ON timetables(created_at)
        """)


def require_owner(owner_id, db_path=DEFAULT_DB):

    if not isinstance(owner_id, str) or not owner_id:

        raise PermissionError("Authentication required.")

    init_storage(db_path)

    with connect(db_path) as connection:

        row = connection.execute(
            "SELECT id FROM users WHERE id = ?",
            (owner_id,)
        ).fetchone()

    if row is None:

        raise PermissionError("Invalid user account.")

    return owner_id


def validate_name(name):

    if not isinstance(name, str):
        raise ValueError("Invalid timetable name.")

    name = name.strip()

    if not name:
        raise ValueError(
            "Timetable name cannot be empty."
        )

    if len(name) > 150:
        raise ValueError(
            "Timetable name cannot exceed 150 characters."
        )

    return name


def instance_to_dataset(inst):

    return {
        "name": inst.name,
        "days": inst.days,
        "slots": list(inst.slots),
        "rooms": [
            {
                "id": room.id,
                "capacity": room.capacity,
                "kind": room.kind
            }
            for room in inst.rooms
        ],
        "sessions": [
            {
                "id": session.id,
                "course": session.course,
                "group": session.group,
                "instructor": session.instructor,
                "sections": list(session.sections),
                "size": session.size,
                "duration": session.duration,
                "kind": session.kind
            }
            for session in inst.sessions
        ],
        "instructor_unavailable": {
            instructor: [
                list(period)
                for period in sorted(periods)
            ]
            for instructor, periods in
            inst.instructor_unavailable.items()
        },
        "synthetic": inst.synthetic
    }


def make_payload(result):

    return {
        "format_version": 1,
        "dataset": instance_to_dataset(
            result["instance"]
        ),
        "assignment": {
            sid: list(value)
            for sid, value in
            result["assignment"].items()
        },
        "algorithm": result["method"],
        "weights": normalize_weights(
            result.get("weights")
        ),
        "statistics": result.get("stats", {}),
        "dataset_source": result.get(
            "dataset_source", "Saved dataset"
        )
    }


def restore_payload(payload):

    if not isinstance(payload, dict):
        raise ValueError("Invalid timetable backup.")

    if payload.get("format_version") != 1:
        raise ValueError(
            "Unsupported timetable backup version."
        )

    inst = to_instance(
        payload["dataset"]
    )

    raw = payload["assignment"]

    if not isinstance(raw, dict):
        raise ValueError("Invalid assignment format.")

    session_ids = {
        session.id for session in inst.sessions
    }

    room_ids = {
        room.id for room in inst.rooms
    }

    assignment = {}

    for sid, value in raw.items():

        if sid not in session_ids:

            raise ValueError(
                f"Unknown session: {sid}"
            )

        if (
            not isinstance(value, (list, tuple))
            or len(value) != 3
        ):

            raise ValueError(
                f"Invalid assignment for {sid}"
            )

        day, slot, room = value

        if (
            type(day) is not int
            or type(slot) is not int
            or not 0 <= day < inst.days
            or slot not in inst.slots
            or room not in room_ids
        ):

            raise ValueError(
                f"Invalid timetable value for {sid}"
            )

        assignment[sid] = (
            day, slot, room
        )

    stats = payload.get("statistics", {})

    if not isinstance(stats, dict):
        raise ValueError("Invalid statistics.")

    restrictions = stats.get(
        "restrictions", []
    )

    if not isinstance(restrictions, list):
        raise ValueError("Invalid restrictions.")

    validate_restrictions(
        inst, restrictions
    )

    return {
        "instance": inst,
        "assignment": assignment,
        "method": str(payload["algorithm"]),
        "stats": stats,
        "weights": normalize_weights(
            payload.get("weights")
        ),
        "dataset_source": payload.get(
            "dataset_source", "Saved dataset"
        )
    }


def evaluate_result(result):

    inst = result["instance"]

    assignment = result["assignment"]

    summary = timetable_summary(
        inst,
        assignment,
        weights=result.get("weights")
    )

    restrictions = result.get(
        "stats", {}
    ).get("restrictions", [])

    violations = repair_violations(
        inst,
        assignment,
        restrictions
    )

    return {
        "valid": (
            summary["valid"]
            and not violations
        ),
        "hard_violations": len(violations),
        "soft_penalty": summary["soft_penalty"]
    }


def save_timetable(
    name,
    result,
    parent_id=None,
    db_path=DEFAULT_DB,
    *,
    owner_id
):

    require_owner(owner_id, db_path)

    name = validate_name(name)

    payload = make_payload(result)

    restored = restore_payload(payload)

    summary = evaluate_result(restored)

    timetable_id = uuid.uuid4().hex

    created_at = datetime.now(
        timezone.utc
    ).isoformat()

    init_storage(db_path)

    with connect(db_path) as connection:

        version = 1

        if parent_id is not None:

            parent = connection.execute(
                """
                SELECT version
                FROM timetables
                WHERE id = ? AND owner_id = ?
                """,
                (parent_id, owner_id)
            ).fetchone()

            if parent is None:

                raise ValueError(
                    "Parent timetable does not exist."
                )

            version = parent["version"] + 1

        connection.execute("""
            INSERT INTO timetables (
                id,
                owner_id,
                name,
                dataset_name,
                created_at,
                algorithm,
                n_sessions,
                valid,
                hard_violations,
                soft_penalty,
                parent_id,
                version,
                payload
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            timetable_id,
            owner_id,
            name,
            restored["instance"].name,
            created_at,
            restored["method"],
            len(restored["instance"].sessions),
            int(summary["valid"]),
            summary["hard_violations"],
            summary["soft_penalty"],
            parent_id,
            version,
            json.dumps(
                payload,
                ensure_ascii=False,
                allow_nan=False
            )
        ))

    return timetable_id


def list_timetables(
    search="",
    db_path=DEFAULT_DB,
    *,
    owner_id
):

    require_owner(owner_id, db_path)

    init_storage(db_path)

    with connect(db_path) as connection:

        rows = connection.execute("""
            SELECT
                id,
                name,
                dataset_name,
                created_at,
                algorithm,
                n_sessions,
                valid,
                hard_violations,
                soft_penalty,
                parent_id,
                version
            FROM timetables
            WHERE owner_id = ?
                AND (name LIKE ? OR dataset_name LIKE ?)
            ORDER BY created_at DESC
        """, (
            owner_id,
            f"%{search}%",
            f"%{search}%"
        )).fetchall()

    return [
        dict(row) for row in rows
    ]


def load_timetable(
    timetable_id,
    db_path=DEFAULT_DB,
    *,
    owner_id
):

    require_owner(owner_id, db_path)

    init_storage(db_path)

    with connect(db_path) as connection:

        row = connection.execute("""
            SELECT *
            FROM timetables
            WHERE id = ? AND owner_id = ?
        """, (
            timetable_id,
            owner_id
        )).fetchone()

    if row is None:
        raise KeyError("Timetable not found.")

    result = restore_payload(
        json.loads(row["payload"])
    )

    result["saved_id"] = row["id"]

    result["timetable_name"] = row["name"]

    result["parent_id"] = row["parent_id"]

    result["version"] = row["version"]

    return result


def rename_timetable(
    timetable_id,
    name,
    db_path=DEFAULT_DB,
    *,
    owner_id
):

    require_owner(owner_id, db_path)

    name = validate_name(name)

    init_storage(db_path)

    with connect(db_path) as connection:

        cursor = connection.execute("""
            UPDATE timetables
            SET name = ?
            WHERE id = ? AND owner_id = ?
        """, (
            name,
            timetable_id,
            owner_id
        ))

        return cursor.rowcount == 1


def delete_timetable(
    timetable_id,
    db_path=DEFAULT_DB,
    *,
    owner_id
):

    require_owner(owner_id, db_path)

    init_storage(db_path)

    with connect(db_path) as connection:

        cursor = connection.execute("""
            DELETE FROM timetables
            WHERE id = ? AND owner_id = ?
        """, (
            timetable_id,
            owner_id
        ))

        return cursor.rowcount == 1


def export_backup(result):

    return json.dumps(
        {
            "timetable_name": result.get(
                "timetable_name",
                result["instance"].name
            ),
            "payload": make_payload(result)
        },
        indent=4,
        ensure_ascii=False,
        allow_nan=False
    )


def import_backup(
    content,
    db_path=DEFAULT_DB,
    *,
    owner_id
):

    require_owner(owner_id, db_path)

    if len(content) > 10 * 1024 * 1024:

        raise ValueError(
            "Backup exceeds the 10 MB limit."
        )

    backup = json.loads(
        content.decode("utf-8-sig")
    )

    name = validate_name(
        backup["timetable_name"]
    )

    result = restore_payload(
        backup["payload"]
    )

    return save_timetable(
        name,
        result,
        db_path=db_path,
        owner_id=owner_id
    )