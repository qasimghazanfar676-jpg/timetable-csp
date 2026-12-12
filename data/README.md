# Timetable Dataset Schema

## Files

- real_instance.json: Real SEECS scheduling problem.
- real_assignment.json: Original timetable assignments.

## Instance Schema

The following example uses illustrative data only.

```json
{
    "name": "example",
    "days": 5,
    "slots": [0, 1, 2, 3, 4],
    "synthetic": true,
    "rooms": [
        {
            "id": "R1",
            "capacity": 40,
            "kind": "lecture"
        }
    ],
    "sessions": [
        {
            "id": "S001",
            "course": "Example Course",
            "group": "Gp-01",
            "instructor": "Example Instructor",
            "sections": ["Section-A"],
            "size": 30,
            "duration": 1,
            "kind": "lecture"
        }
    ],
    "instructor_unavailable": {}
}
```

## Assignment Schema

```json
{
    "S001": [0, 2, "R1"]
}
```

Each assignment contains [day, start_slot, room_id].

## Conventions

- Days use zero-based indexing: Monday = 0, Friday = 4.
- Slots use zero-based indexing.
- Duration represents consecutive hourly slots.
- Room and session IDs must be unique.
- Joint sessions contain multiple section IDs.
- Unknown room capacities and session sizes are stored as null.
- Unknown room or session types are recorded as "unknown".
- Real datasets use synthetic = false.
- Generated datasets use synthetic = true.
- Missing real-world information must not be fabricated.
- Instructor unavailability maps instructor IDs or names
  to lists of [day, slot] pairs.