import json
from dataclasses import dataclass, field, asdict
from pathlib import Path


@dataclass
class Room:
    id: str
    capacity: int | None
    kind: str


@dataclass
class Session:
    id: str
    course: str
    group: str
    instructor: str
    sections: tuple[str, ...]
    size: int | None
    duration: int = 1
    kind: str = "lecture"


@dataclass
class Instance:
    name: str
    days: int = 5
    slots: list[int] = field(default_factory=list)
    rooms: list[Room] = field(default_factory=list)
    sessions: list[Session] = field(default_factory=list)
    instructor_unavailable: dict[str, set[tuple[int, int]]] = field(
        default_factory=dict
    )
    synthetic: bool = False


def load_instance(path):
    with open(path, "r", encoding="utf-8") as file:
        data = json.load(file)

    rooms = [Room(**room) for room in data["rooms"]]

    sessions = [
        Session(**{**session, "sections": tuple(session["sections"])})
        for session in data["sessions"]
    ]

    unavailable = {
        instructor: {tuple(slot) for slot in slots}
        for instructor, slots in data.get(
            "instructor_unavailable", {}
        ).items()
    }

    return Instance(
        name=data["name"],
        days=data.get("days", 5),
        slots=data["slots"],
        rooms=rooms,
        sessions=sessions,
        instructor_unavailable=unavailable,
        synthetic=data.get("synthetic", False)
    )


def save_instance(inst, path):
    data = asdict(inst)

    # Convert sets into sorted lists for JSON compatibility.
    data["instructor_unavailable"] = {
        instructor: sorted(slots)
        for instructor, slots in inst.instructor_unavailable.items()
    }

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)