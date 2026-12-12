import json
from ttsched.model import load_instance, save_instance


def test_real_instance_load():
    inst = load_instance("data/real_instance.json")

    assert inst.synthetic is False
    assert inst.days == 5
    assert len(inst.sessions) == 41
    assert len(inst.rooms) == 11
    assert len({s.instructor for s in inst.sessions}) == 12
    assert len({g for s in inst.sessions for g in s.sections}) == 18


def test_unique_ids():
    inst = load_instance("data/real_instance.json")

    session_ids = [s.id for s in inst.sessions]
    room_ids = [r.id for r in inst.rooms]

    assert len(session_ids) == len(set(session_ids))
    assert len(room_ids) == len(set(room_ids))


def test_json_roundtrip(tmp_path):
    original = load_instance("data/real_instance.json")
    path = tmp_path / "instance.json"

    save_instance(original, path)
    restored = load_instance(path)

    assert original == restored


def test_real_assignment():
    inst = load_instance("data/real_instance.json")

    with open("data/real_assignment.json", encoding="utf-8") as file:
        assignment = json.load(file)

    session_ids = {s.id for s in inst.sessions}
    room_ids = {r.id for r in inst.rooms}

    assert set(assignment) == session_ids

    for day, slot, room in assignment.values():
        assert 0 <= day < inst.days
        assert slot in inst.slots
        assert room in room_ids