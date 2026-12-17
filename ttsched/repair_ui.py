import pandas as pd

from ttsched.user_storage import (
    save_timetable,
    load_timetable
)
import streamlit as st

from ttsched.display import (
    day_name,
    slot_label,
    get_filter_options
)

from ttsched.repair import (
    repair_timetable,
    repair_violations
)


def format_assignment(value):

    if value is None:
        return "Unassigned"

    day, slot, room = value

    return (
        f"{day_name(day)} | "
        f"{slot_label(slot)} | "
        f"{room}"
    )


def repair_page():

    st.title("Timetable Repair")

    notice = st.session_state.pop(
        "repair_notice", None
    )

    if notice:
        st.success(notice)


    st.caption(
        "Resolve unexpected scheduling disruptions "
        "while preserving existing assignments "
        "wherever possible."
    )

    result = st.session_state.get("result")

    if result is None:

        st.info(
            "Generate a timetable or load the original "
            "SEECS timetable before using Repair Mode."
        )

        return

    inst = result["instance"]

    original = result["assignment"]

    weights = result.get("weights")

    options = get_filter_options(inst)

    existing = result.get(
        "stats", {}
    ).get("restrictions", [])

    st.subheader(inst.name)

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Scheduled sessions",
        len(original)
    )

    c2.metric(
        "Total sessions",
        len(inst.sessions)
    )

    c3.metric(
        "Existing restrictions",
        len(existing)
    )

    if existing:

        with st.expander(
            "View existing repair restrictions"
        ):

            st.json(existing)

    # Keep pending changes associated with
    # the current active timetable.

    token = id(result)

    if st.session_state.get(
        "repair_source_token"
    ) != token:

        st.session_state["repair_source_token"] = token

        st.session_state["pending_restrictions"] = []

        st.session_state.pop(
            "repair_preview",
            None
        )

    pending = st.session_state[
        "pending_restrictions"
    ]

    st.subheader("Scheduling disruptions")

    disruption = st.selectbox(
        "Disruption type",
        [
            "Instructor unavailable",
            "Classroom unavailable",
            "Reschedule a session"
        ]
    )

    restriction = None

    with st.form("repair_restriction_form"):

        if disruption == "Instructor unavailable":

            instructor = st.selectbox(
                "Instructor",
                options["instructors"]
            )

        elif disruption == "Classroom unavailable":

            room = st.selectbox(
                "Classroom",
                options["rooms"]
            )

        else:

            session_map = {
                session.id: session
                for session in inst.sessions
            }

            selected = st.selectbox(
                "Session to reschedule",
                list(session_map),
                format_func=lambda sid: (
                    f"{session_map[sid].course} | "
                    f"{sid}"
                )
            )

            requested_room = st.selectbox(
                "Requested classroom",
                ["Any compatible classroom"]
                + options["rooms"]
            )

        c1, c2 = st.columns(2)

        day = c1.selectbox(
            "Day",
            list(range(inst.days)),
            format_func=day_name
        )

        slot = c2.selectbox(
            "Teaching period",
            sorted(inst.slots),
            format_func=slot_label
        )

        add = st.form_submit_button(
            "Add restriction"
        )

    if add:

        if disruption == "Instructor unavailable":

            restriction = {
                "type": "instructor_unavailable",
                "instructor": instructor,
                "day": day,
                "slot": slot
            }

        elif disruption == "Classroom unavailable":

            restriction = {
                "type": "room_unavailable",
                "room": room,
                "day": day,
                "slot": slot
            }

        else:

            restriction = {
                "type": "reschedule_session",
                "session_id": selected,
                "day": day,
                "slot": slot,
                "room": (
                    None
                    if requested_room
                    == "Any compatible classroom"
                    else requested_room
                )
            }

            # Replace an earlier pending request
            # for the same session.

            pending[:] = [
                item
                for item in pending
                if not (
                    item["type"] == "reschedule_session"
                    and item["session_id"] == selected
                )
            ]

        if restriction not in pending:

            pending.append(restriction)

        st.session_state.pop(
            "repair_preview",
            None
        )

        st.success("Restriction added.")

    if pending:

        st.markdown("### Pending restrictions")

        st.dataframe(
            pd.DataFrame(pending),
            hide_index=True
        )

        if st.button("Clear pending restrictions"):

            pending.clear()

            st.session_state.pop(
                "repair_preview",
                None
            )

            st.rerun()

    # Combine existing and new restrictions.
    # A new rescheduling request supersedes
    # an earlier request for the same session.

    rescheduled = {
        item["session_id"]
        for item in pending
        if item["type"] == "reschedule_session"
    }

    restrictions = [
        item
        for item in existing
        if not (
            item["type"] == "reschedule_session"
            and item["session_id"] in rescheduled
        )
    ]

    for item in pending:

        if item not in restrictions:
            restrictions.append(item)

    conflicts = repair_violations(
        inst,
        original,
        restrictions
    )

    st.subheader("Conflict detection")

    if conflicts:

        st.warning(
            f"{len(conflicts)} constraint violations "
            "require attention."
        )

        st.dataframe(
            pd.DataFrame([
                {
                    "Violation": kind,
                    "Sessions": ", ".join(members)
                }
                for kind, members in conflicts
            ]),
            hide_index=True
        )

    else:

        st.success(
            "No conflicts detected under the "
            "current restrictions."
        )

    st.subheader("Repair configuration")

    c1, c2 = st.columns(2)

    time_limit = c1.slider(
        "Repair time budget (seconds)",
        min_value=1,
        max_value=30,
        value=5
    )

    extra_moves = c2.slider(
        "Additional sessions allowed to move",
        min_value=0,
        max_value=10,
        value=3
    )

    if st.button(
        "Repair timetable",
        type="primary"
    ):

        st.session_state.pop(
            "repair_preview",
            None
        )

        try:

            with st.spinner(
                "Searching for a feasible repair..."
            ):

                repaired, stats = repair_timetable(
                    inst,
                    original,
                    restrictions=restrictions,
                    weights=weights,
                    time_limit=time_limit,
                    max_extra_moves=extra_moves
                )

            if repaired is None:

                st.error(
                    "No valid repair was found. "
                    "The original timetable has "
                    "not been modified."
                )

                st.json(stats)

            else:

                st.session_state["repair_preview"] = {
                    "assignment": repaired,
                    "stats": stats
                }

        except Exception as error:

            st.error(f"Repair failed: {error}")

    preview = st.session_state.get(
        "repair_preview"
    )

    if preview is None:
        return

    repaired = preview["assignment"]

    stats = preview["stats"]

    st.divider()

    st.subheader("Repair results")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Changed sessions",
        stats["changed_count"]
    )

    c2.metric(
        "Unchanged sessions",
        stats["unchanged_count"]
    )

    c3.metric(
        "Hard violations",
        stats["hard_violations"]
    )

    c4.metric(
        "Execution time",
        f"{stats['time_s']:.3f} s"
    )

    if stats["timed_out"]:

        st.info(
            "The time budget expired. "
            "The best feasible repair found "
            "has been retained."
        )

    c1, c2 = st.columns(2)

    c1.metric(
        "Original soft penalty",
        stats["initial_soft_penalty"]
    )

    c2.metric(
        "Repaired soft penalty",
        stats["soft_penalty"]
    )

    st.caption(
        "Repair prioritizes feasibility and minimum "
        "disruption over soft penalty optimization."
    )

    session_map = {
        session.id: session
        for session in inst.sessions
    }

    changes = []

    for sid in stats["changed_sessions"]:

        changes.append({
            "Session": sid,
            "Course": session_map[sid].course,
            "Before": format_assignment(
                original.get(sid)
            ),
            "After": format_assignment(
                repaired.get(sid)
            )
        })

    if changes:

        st.markdown("### Before and after comparison")

        st.dataframe(
            pd.DataFrame(changes),
            hide_index=True
        )

    else:

        st.info(
            "No session assignments needed to change."
        )

    st.subheader("Save repaired version")

    original_name = result.get(
        "timetable_name",
        inst.name
    )

    next_version = result.get("version", 1) + 1

    repaired_name = st.text_input(
        "Repaired timetable name",
        value=f"{original_name} (v{next_version})",
        max_chars=150,
        key=f"repair_name_{id(result)}"
    )

    save_version = st.checkbox(
        "Save repaired timetable permanently",
        value=True
    )

    c1, c2 = st.columns(2)

    apply = c1.button(
        "Apply repaired timetable",
        type="primary"
    )

    discard = c2.button(
        "Discard repair"
    )

    if apply:

        updated_result = {
            **result,
            "assignment": repaired,
            "method": "Timetable Repair",
            "stats": stats,
            "timetable_name": repaired_name.strip()
        }

        parent_id = result.get("saved_id")

        updated_result.pop("saved_id", None)

        updated_result.pop("parent_id", None)

        updated_result.pop("version", None)

        if not repaired_name.strip():

            st.error(
                "Enter a name for the repaired timetable."
            )

            return

        if save_version:

            try:

                if parent_id is None:

                    parent_id = save_timetable(
                        original_name,
                        result
                    )

                new_id = save_timetable(
                    repaired_name,
                    updated_result,
                    parent_id=parent_id
                )

                updated_result = load_timetable(
                    new_id
                )

            except Exception as error:

                st.error(
                    f"Could not save repaired timetable: {error}"
                )

                return

        st.session_state["result"] = updated_result

        st.session_state.pop(
            "repair_preview",
            None
        )

        st.session_state["pending_restrictions"] = []

        st.session_state["repair_notice"] = (
            "Repaired timetable applied successfully."
        )

        st.rerun()

    if discard:

        st.session_state.pop(
            "repair_preview",
            None
        )

        st.rerun()