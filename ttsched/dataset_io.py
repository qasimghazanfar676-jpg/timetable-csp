

import io
import json
import csv
import zipfile
import tempfile

from pathlib import Path

import pandas as pd

from ttsched.model import load_instance


MAX_SESSIONS = 500
MAX_ROOMS = 100
MAX_FILE_SIZE = 10 * 1024 * 1024


def example_dataset():

    return {
        "name": "Custom University Timetable",
        "days": 5,
        "slots": [0, 1, 2, 3, 5, 6, 7],
        "rooms": [
            {
                "id": "R101",
                "capacity": 60,
                "kind": "lecture"
            },
            {
                "id": "LAB01",
                "capacity": 40,
                "kind": "lab"
            }
        ],
        "sessions": [
            {
                "id": "S001",
                "course": "Artificial Intelligence",
                "group": "BS AI",
                "instructor": "Instructor A",
                "sections": ["AI-A"],
                "size": 40,
                "duration": 1,
                "kind": "lecture"
            },
            {
                "id": "S002",
                "course": "Programming Lab",
                "group": "BS AI",
                "instructor": "Instructor B",
                "sections": ["AI-A"],
                "size": 35,
                "duration": 2,
                "kind": "lab"
            }
        ],
        "instructor_unavailable": {
            "Instructor A": [[0, 0]]
        },
        "synthetic": False
    }


def validate_dataset(data):

    errors = []

    if not isinstance(data, dict):
        return ["Dataset must be a JSON object."]

    required = [
        "name", "days", "slots",
        "rooms", "sessions"
    ]

    for key in required:
        if key not in data:
            errors.append(f"Missing field: {key}")

    if errors:
        return errors

    days = data["days"]
    slots = data["slots"]
    rooms = data["rooms"]
    sessions = data["sessions"]

    if not isinstance(data["name"], str) or not data["name"].strip():
        errors.append("Dataset name cannot be empty.")

    if type(days) is not int or not 1 <= days <= 7:
        errors.append("Teaching days must be between 1 and 7.")

    if (
        not isinstance(slots, list)
        or not slots
        or any(
            type(slot) is not int
            or not 0 <= slot <= 15
            for slot in slots
        )
    ):
        errors.append("Slots must be integers between 0 and 15.")

    elif len(slots) != len(set(slots)):
        errors.append("Teaching slots must be unique.")

    if not isinstance(rooms, list) or not rooms:
        errors.append("At least one room is required.")

    elif len(rooms) > MAX_ROOMS:
        errors.append(f"Maximum {MAX_ROOMS} rooms supported.")

    if not isinstance(sessions, list) or not sessions:
        errors.append("At least one session is required.")

    elif len(sessions) > MAX_SESSIONS:
        errors.append(f"Maximum {MAX_SESSIONS} sessions supported.")

    if errors:
        return errors

    room_ids = set()
    session_ids = set()
    instructors = set()

    for index, room in enumerate(rooms, 1):

        prefix = f"Room {index}"

        if not isinstance(room, dict):
            errors.append(f"{prefix}: invalid record.")
            continue

        room_id = room.get("id")

        if not isinstance(room_id, str) or not room_id.strip():
            errors.append(f"{prefix}: ID is required.")

        elif room_id in room_ids:
            errors.append(f"Duplicate room ID: {room_id}")

        else:
            room_ids.add(room_id)

        capacity = room.get("capacity")

        if capacity is not None and (
            type(capacity) is not int
            or capacity <= 0
        ):
            errors.append(f"{prefix}: invalid capacity.")

        if room.get("kind") not in {
            "lecture", "lab", "unknown"
        }:
            errors.append(f"{prefix}: invalid room type.")

    for index, session in enumerate(sessions, 1):

        prefix = f"Session {index}"

        if not isinstance(session, dict):
            errors.append(f"{prefix}: invalid record.")
            continue

        for key in [
            "id", "course", "group", "instructor"
        ]:

            value = session.get(key)

            if not isinstance(value, str) or not value.strip():
                errors.append(f"{prefix}: {key} is required.")

        sid = session.get("id")

        if isinstance(sid, str) and sid.strip():

            if sid in session_ids:
                errors.append(f"Duplicate session ID: {sid}")

            session_ids.add(sid)

        instructor = session.get("instructor")

        if isinstance(instructor, str) and instructor.strip():
            instructors.add(instructor)

        sections = session.get("sections")

        if (
            not isinstance(sections, list)
            or not sections
            or any(
                not isinstance(section, str)
                or not section.strip()
                for section in sections
            )
        ):
            errors.append(f"{prefix}: student groups are required.")

        elif len(sections) != len(set(sections)):
            errors.append(f"{prefix}: duplicate student groups.")

        size = session.get("size")

        if size is not None and (
            type(size) is not int
            or size <= 0
        ):
            errors.append(f"{prefix}: invalid student count.")

        duration = session.get("duration")

        if type(duration) is not int or duration < 1:
            errors.append(f"{prefix}: invalid duration.")

        elif not any(
            all(
                start + offset in slots
                for offset in range(duration)
            )
            for start in slots
        ):
            errors.append(
                f"{prefix}: duration cannot fit the teaching grid."
            )

        if session.get("kind") not in {
            "lecture", "lab", "unknown"
        }:
            errors.append(f"{prefix}: invalid session type.")

    unavailable = data.get(
        "instructor_unavailable", {}
    )

    if not isinstance(unavailable, dict):

        errors.append(
            "Instructor availability must be an object."
        )

    else:

        for instructor, periods in unavailable.items():

            if instructor not in instructors:
                errors.append(f"Unknown instructor: {instructor}")

            if not isinstance(periods, list):
                errors.append(f"Invalid availability: {instructor}")
                continue

            for period in periods:

                if (
                    not isinstance(period, (list, tuple))
                    or len(period) != 2
                    or type(period[0]) is not int
                    or type(period[1]) is not int
                    or not 0 <= period[0] < days
                    or period[1] not in slots
                ):
                    errors.append(
                        f"Invalid unavailable period: "
                        f"{instructor} {period}"
                    )

    return errors


def dataset_json(data):

    return json.dumps(
        data,
        indent=4,
        ensure_ascii=False
    )


def to_instance(data):

    errors = validate_dataset(data)

    if errors:
        raise ValueError("\n".join(errors))

    normalized = dict(data)

    normalized.setdefault(
        "instructor_unavailable", {}
    )

    normalized.setdefault(
        "synthetic", False
    )

    with tempfile.TemporaryDirectory() as folder:

        path = Path(folder) / "dataset.json"

        path.write_text(
            dataset_json(normalized),
            encoding="utf-8"
        )

        return load_instance(path)


def dataset_tables(data):

    config = pd.DataFrame([{
        "name": data["name"],
        "days": data["days"],
        "slots": ",".join(
            map(str, data["slots"])
        )
    }])

    rooms = pd.DataFrame(data["rooms"])

    sessions = pd.DataFrame([
        {
            **session,
            "sections": ";".join(
                session["sections"]
            )
        }
        for session in data["sessions"]
    ])

    availability = pd.DataFrame(
        [
            {
                "instructor": instructor,
                "day": day,
                "slot": slot
            }
            for instructor, periods in data.get(
                "instructor_unavailable", {}
            ).items()
            for day, slot in periods
        ],
        columns=["instructor", "day", "slot"]
    )

    return {
        "config": config,
        "rooms": rooms,
        "sessions": sessions,
        "unavailable": availability
    }


def optional_int(value):

    if value is None or pd.isna(value):
        return None

    if str(value).strip() == "":
        return None

    number = float(value)

    if not number.is_integer():
        raise ValueError(
            f"Expected whole number: {value}"
        )

    return int(number)


def required_int(value):

    result = optional_int(value)

    if result is None:
        raise ValueError("Missing required integer.")

    return result


def clean_text(value):

    if value is None or pd.isna(value):
        return ""

    return str(value).strip()


def tables_to_dataset(tables):

    required = {
        "config", "rooms", "sessions"
    }

    if not required.issubset(tables):
        raise ValueError(
            "Required tables: config, rooms, sessions."
        )

    if len(tables["config"]) != 1:
        raise ValueError(
            "Configuration must contain exactly one row."
        )

    config = tables["config"].iloc[0]

    data = {
        "name": clean_text(config["name"]),
        "days": required_int(config["days"]),
        "slots": [
            required_int(value)
            for value in clean_text(
                config["slots"]
            ).split(",")
        ],
        "rooms": [],
        "sessions": [],
        "instructor_unavailable": {},
        "synthetic": False
    }

    for _, row in tables["rooms"].iterrows():

        data["rooms"].append({
            "id": clean_text(row["id"]),
            "capacity": optional_int(row["capacity"]),
            "kind": clean_text(row["kind"])
        })

    for _, row in tables["sessions"].iterrows():

        data["sessions"].append({
            "id": clean_text(row["id"]),
            "course": clean_text(row["course"]),
            "group": clean_text(row["group"]),
            "instructor": clean_text(row["instructor"]),
            "sections": [
                section.strip()
                for section in clean_text(
                    row["sections"]
                ).split(";")
                if section.strip()
            ],
            "size": optional_int(row["size"]),
            "duration": required_int(row["duration"]),
            "kind": clean_text(row["kind"])
        })

    if "unavailable" in tables:

        for _, row in tables["unavailable"].iterrows():

            instructor = clean_text(
                row["instructor"]
            )

            data["instructor_unavailable"].setdefault(
                instructor, []
            ).append([
                required_int(row["day"]),
                required_int(row["slot"])
            ])

    errors = validate_dataset(data)

    if errors:
        raise ValueError("\n".join(errors))

    return data


def export_excel(data):

    buffer = io.BytesIO()

    with pd.ExcelWriter(
        buffer,
        engine="openpyxl"
    ) as writer:

        for name, table in dataset_tables(data).items():

            table.to_excel(
                writer,
                sheet_name=name,
                index=False
            )

    return buffer.getvalue()


def export_csv_bundle(data):

    buffer = io.BytesIO()

    with zipfile.ZipFile(
        buffer,
        "w",
        zipfile.ZIP_DEFLATED
    ) as archive:

        for name, table in dataset_tables(data).items():

            archive.writestr(
                f"{name}.csv",
                table.to_csv(index=False)
            )

    return buffer.getvalue()


def import_dataset(filename, content):

    if len(content) > MAX_FILE_SIZE:
        raise ValueError("File exceeds the 10 MB limit.")

    extension = Path(filename).suffix.lower()

    if extension == ".json":

        data = json.loads(
            content.decode("utf-8-sig")
        )

    elif extension == ".xlsx":

        with zipfile.ZipFile(
            io.BytesIO(content)
        ) as archive:

            if sum(
                item.file_size
                for item in archive.infolist()
            ) > 50 * 1024 * 1024:

                raise ValueError(
                    "Expanded workbook is too large."
                )

        tables = pd.read_excel(
            io.BytesIO(content),
            sheet_name=None,
            engine="openpyxl",
            dtype=str
        )

        data = tables_to_dataset(tables)

    elif extension == ".zip":

        tables = {}

        with zipfile.ZipFile(
            io.BytesIO(content)
        ) as archive:

            if sum(
                item.file_size
                for item in archive.infolist()
            ) > 50 * 1024 * 1024:

                raise ValueError(
                    "Expanded CSV bundle is too large."
                )

            for name in [
                "config",
                "rooms",
                "sessions",
                "unavailable"
            ]:

                filename = f"{name}.csv"

                if filename in archive.namelist():

                    tables[name] = pd.read_csv(
                        io.BytesIO(
                            archive.read(filename)
                        ),
                        dtype=str
                    )

        data = tables_to_dataset(tables)

    else:

        raise ValueError(
            "Supported formats: JSON, XLSX and CSV ZIP."
        )

    errors = validate_dataset(data)

    if errors:
        raise ValueError("\n".join(errors))

    return data