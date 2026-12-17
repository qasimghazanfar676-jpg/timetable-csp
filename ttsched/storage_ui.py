import streamlit as st
import pandas as pd

from ttsched.user_storage import (
    save_timetable,
    list_timetables,
    load_timetable,
    rename_timetable,
    delete_timetable,
    evaluate_result,
    export_backup,
    import_backup
)

from ttsched.display import assignment_rows


def save_active_timetable():

    result = st.session_state.get("result")

    if result is None:
        return

    st.subheader("Save timetable")

    if result.get("saved_id"):

        st.success(
            f"Saved timetable: "
            f"{result['timetable_name']}"
        )

        st.caption(
            f"Version {result.get('version', 1)}"
        )

    default_name = result.get(
        "timetable_name",
        result["instance"].name
    )

    name = st.text_input(
        "Timetable name",
        value=default_name,
        max_chars=150,
        key=f"save_name_{id(result)}"
    )

    summary = evaluate_result(result)

    if not summary["valid"]:

        st.warning(
            "This timetable is invalid or incomplete. "
            "It can be saved for diagnostic purposes."
        )

    if st.button(
        "Save timetable to library",
        key="save_active_timetable"
    ):

        try:

            timetable_id = save_timetable(
                name,
                result,
                parent_id=result.get("saved_id")
            )

            st.session_state["result"] = load_timetable(
                timetable_id
            )

            st.rerun()

        except Exception as error:

            st.error(str(error))


def saved_timetables_page():

    st.title("Saved Timetables")

    st.caption(
        "Manage, restore and repair permanently "
        "saved university timetables."
    )

    notice = st.session_state.pop(
        "storage_notice", None
    )

    if notice:
        st.success(notice)

    records = list_timetables()

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Saved timetables",
        len(records)
    )

    c2.metric(
        "Valid timetables",
        sum(row["valid"] for row in records)
    )

    c3.metric(
        "Repaired timetables",
        sum(
            row["algorithm"] == "Timetable Repair"
            for row in records
        )
    )

    if st.session_state.get("result") is not None:

        with st.expander(
            "Save current active timetable"
        ):

            save_active_timetable()

    with st.expander(
        "Restore timetable from JSON backup"
    ):

        backup = st.file_uploader(
            "Select timetable backup",
            type=["json"],
            key="restore_backup"
        )

        if st.button("Import timetable backup"):

            if backup is None:

                st.warning(
                    "Select a backup file first."
                )

            else:

                try:

                    timetable_id = import_backup(
                        backup.getvalue()
                    )

                    st.session_state["result"] = (
                        load_timetable(timetable_id)
                    )

                    st.session_state["storage_notice"] = (
                        "Timetable backup restored."
                    )

                    st.rerun()

                except Exception as error:

                    st.error(str(error))

    st.divider()

    search = st.text_input(
        "Search saved timetables",
        placeholder="Search by timetable or dataset name"
    )

    filtered = list_timetables(search)

    if not filtered:

        st.info(
            "No matching saved timetables."
        )

        return

    for record in filtered:

        tid = record["id"]

        with st.container(border=True):

            st.subheader(record["name"])

            st.caption(
                f"{record['dataset_name']} | "
                f"{record['algorithm']} | "
                f"Version {record['version']}"
            )

            st.caption(
                f"Created: {record['created_at'][:19]} UTC"
            )

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Sessions",
                record["n_sessions"]
            )

            c2.metric(
                "Hard violations",
                record["hard_violations"]
            )

            c3.metric(
                "Soft penalty",
                record["soft_penalty"]
            )

            if record["valid"]:

                st.success("Valid timetable")

            else:

                st.warning(
                    "Invalid or incomplete timetable"
                )

            if record["parent_id"]:

                st.caption(
                    "This timetable is a version "
                    "of an earlier saved timetable."
                )

            c1, c2 = st.columns(2)

            if c1.button(
                "Load timetable",
                key=f"load_{tid}",
                type="primary"
            ):

                try:

                    st.session_state["result"] = (
                        load_timetable(tid)
                    )

                    st.session_state.pop(
                        "repair_preview", None
                    )

                    st.session_state["storage_notice"] = (
                        f"Loaded {record['name']}. "
                        "Open Timetable Generator, "
                        "Analysis or Repair."
                    )

                    st.rerun()

                except Exception as error:

                    st.error(str(error))

            try:

                saved_result = load_timetable(tid)

                c2.download_button(
                    "Download backup",
                    data=export_backup(saved_result),
                    file_name=f"timetable_{tid[:8]}.json",
                    mime="application/json",
                    key=f"backup_{tid}"
                )

            except Exception as error:

                saved_result = None

                st.error(
                    f"Cannot restore record: {error}"
                )

            with st.expander(
                "View timetable",
                expanded=False
            ):

                if saved_result is not None:

                    rows = assignment_rows(
                        saved_result["instance"],
                        saved_result["assignment"]
                    )

                    st.dataframe(
                        pd.DataFrame(rows),
                        hide_index=True
                    )

            with st.expander("Manage timetable"):

                new_name = st.text_input(
                    "Rename timetable",
                    value=record["name"],
                    max_chars=150,
                    key=f"rename_input_{tid}"
                )

                if st.button(
                    "Confirm rename",
                    key=f"rename_{tid}"
                ):

                    try:

                        rename_timetable(
                            tid, new_name
                        )

                        active = st.session_state.get(
                            "result"
                        )

                        if (
                            active
                            and active.get("saved_id") == tid
                        ):

                            active["timetable_name"] = (
                                new_name.strip()
                            )

                        st.session_state["storage_notice"] = (
                            "Timetable renamed."
                        )

                        st.rerun()

                    except Exception as error:

                        st.error(str(error))

                confirmed = st.checkbox(
                    "Confirm permanent deletion",
                    key=f"confirm_delete_{tid}"
                )

                if st.button(
                    "Delete timetable",
                    key=f"delete_{tid}",
                    disabled=not confirmed
                ):

                    delete_timetable(tid)

                    active = st.session_state.get(
                        "result"
                    )

                    if (
                        active
                        and active.get("saved_id") == tid
                    ):

                        active.pop("saved_id", None)

                        active.pop("version", None)

                        active.pop("parent_id", None)

                    st.session_state["storage_notice"] = (
                        "Timetable deleted."
                    )

                    st.rerun()