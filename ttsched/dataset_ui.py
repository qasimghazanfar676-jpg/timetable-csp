import streamlit as st
import pandas as pd

from ttsched.dataset_io import (
    example_dataset,
    dataset_json,
    dataset_tables,
    tables_to_dataset,
    validate_dataset,
    to_instance,
    import_dataset,
    export_excel,
    export_csv_bundle
)


def template_downloads():

    template = example_dataset()

    st.markdown("### Download dataset templates")

    st.caption(
        "Download a template, replace the example "
        "records with your own data, and upload it."
    )

    c1, c2, c3 = st.columns(3)

    c1.download_button(
        "JSON template",
        data=dataset_json(template),
        file_name="dataset_template.json",
        mime="application/json"
    )

    c2.download_button(
        "Excel template",
        data=export_excel(template),
        file_name="dataset_template.xlsx",
        mime=(
            "application/vnd.openxmlformats-"
            "officedocument.spreadsheetml.sheet"
        )
    )

    c3.download_button(
        "CSV template bundle",
        data=export_csv_bundle(template),
        file_name="dataset_template.zip",
        mime="application/zip"
    )


def activate_dataset(data):

    errors = validate_dataset(data)

    if errors:

        for error in errors:
            st.error(error)

        return False

    try:

        inst = to_instance(data)

        st.session_state["custom_dataset"] = data

        st.session_state.pop("result", None)

        st.success(
            f"Dataset activated: {inst.name}"
        )

        return True

    except Exception as error:

        st.error(str(error))

        return False


def upload_dataset_page():

    st.subheader("Import your own dataset")

    uploaded = st.file_uploader(
        "Upload scheduling requirements",
        type=["json", "xlsx", "zip"]
    )

    st.caption(
        "ZIP files must contain the CSV tables "
        "provided in the downloadable template."
    )

    if uploaded is not None:

        if st.button(
            "Validate and activate dataset",
            type="primary",
            key="activate_uploaded"
        ):

            try:

                data = import_dataset(
                    uploaded.name,
                    uploaded.getvalue()
                )

                activate_dataset(data)

            except Exception as error:

                st.error(str(error))


def manual_dataset_page():

    st.subheader("Build your own dataset")

    source = st.session_state.get(
        "custom_dataset",
        example_dataset()
    )

    tables = dataset_tables(source)

    name = st.text_input(
        "Dataset or institution name",
        value=source["name"]
    )

    c1, c2 = st.columns(2)

    days = c1.number_input(
        "Teaching days per week",
        min_value=1,
        max_value=7,
        value=source["days"],
        step=1
    )

    slots = c2.multiselect(
        "Available teaching slots",
        options=list(range(16)),
        default=source["slots"],
        format_func=lambda slot: (
            f"Slot {slot} | "
            f"{8 + slot:02d}:00–"
            f"{9 + slot:02d}:00"
        )
    )

    st.caption(
        "Exclude lunch and other unavailable periods. "
        "Slot numbering starts at zero, corresponding "
        "to 08:00 in the current display model."
    )

    rooms_tab, sessions_tab, unavailable_tab = st.tabs([
        "Rooms",
        "Course sessions",
        "Instructor availability"
    ])

    with rooms_tab:

        st.markdown("### Classroom inventory")

        st.caption(
            "Add or delete classrooms and laboratories. "
            "Each room must have a unique ID."
        )

        rooms = st.data_editor(
            tables["rooms"],
            num_rows="dynamic",
            hide_index=True,
            key="custom_rooms",
            column_config={
                "id": st.column_config.TextColumn(
                    "Room ID",
                    required=True
                ),
                "capacity": st.column_config.NumberColumn(
                    "Capacity",
                    min_value=1,
                    step=1
                ),
                "kind": st.column_config.SelectboxColumn(
                    "Room type",
                    options=[
                        "lecture", "lab", "unknown"
                    ],
                    required=True
                )
            }
        )

    with sessions_tab:

        st.markdown("### Scheduling requirements")

        st.caption(
            "Each row represents one session to schedule. "
            "Use semicolons for joint student groups, "
            "for example AI-A;AI-B."
        )

        sessions = st.data_editor(
            tables["sessions"],
            num_rows="dynamic",
            hide_index=True,
            key="custom_sessions",
            column_config={
                "id": st.column_config.TextColumn(
                    "Session ID",
                    required=True
                ),
                "course": st.column_config.TextColumn(
                    "Course",
                    required=True
                ),
                "group": st.column_config.TextColumn(
                    "Course group",
                    required=True
                ),
                "instructor": st.column_config.TextColumn(
                    "Instructor",
                    required=True
                ),
                "sections": st.column_config.TextColumn(
                    "Student groups",
                    required=True
                ),
                "size": st.column_config.NumberColumn(
                    "Students",
                    min_value=1,
                    step=1
                ),
                "duration": st.column_config.NumberColumn(
                    "Duration (periods)",
                    min_value=1,
                    step=1,
                    required=True
                ),
                "kind": st.column_config.SelectboxColumn(
                    "Required room type",
                    options=[
                        "lecture", "lab", "unknown"
                    ],
                    required=True
                )
            }
        )

    with unavailable_tab:

        st.markdown("### Instructor restrictions")

        st.caption(
            "Add periods during which instructors cannot "
            "teach. Day 0 represents Monday."
        )

        unavailable = st.data_editor(
            tables["unavailable"],
            num_rows="dynamic",
            hide_index=True,
            key="custom_unavailable",
            column_config={
                "instructor": st.column_config.TextColumn(
                    "Instructor",
                    required=True
                ),
                "day": st.column_config.NumberColumn(
                    "Day index",
                    min_value=0,
                    max_value=6,
                    step=1,
                    required=True
                ),
                "slot": st.column_config.NumberColumn(
                    "Slot index",
                    min_value=0,
                    max_value=15,
                    step=1,
                    required=True
                )
            }
        )

    st.divider()

    c1, c2, c3 = st.columns(3)

    c1.metric("Rooms", len(rooms))

    c2.metric("Sessions", len(sessions))

    c3.metric("Teaching periods", int(days) * len(slots))

    if st.button(
        "Validate and activate custom dataset",
        type="primary",
        key="activate_manual"
    ):

        config = pd.DataFrame([{
            "name": name,
            "days": int(days),
            "slots": ",".join(
                map(str, sorted(slots))
            )
        }])

        try:

            data = tables_to_dataset({
                "config": config,
                "rooms": rooms,
                "sessions": sessions,
                "unavailable": unavailable
            })

            activate_dataset(data)

        except Exception as error:

            st.error(str(error))


def active_dataset_page():

    data = st.session_state.get(
        "custom_dataset"
    )

    if data is None:

        st.info(
            "No custom dataset has been activated."
        )

        return

    st.subheader(data["name"])

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Rooms", len(data["rooms"]))

    c2.metric("Sessions", len(data["sessions"]))

    c3.metric(
        "Instructors",
        len({
            session["instructor"]
            for session in data["sessions"]
        })
    )

    c4.metric(
        "Student groups",
        len({
            section
            for session in data["sessions"]
            for section in session["sections"]
        })
    )

    tables = dataset_tables(data)

    st.markdown("### Sessions")

    st.dataframe(
        tables["sessions"],
        hide_index=True
    )

    st.markdown("### Rooms")

    st.dataframe(
        tables["rooms"],
        hide_index=True
    )

    st.markdown("### Export your dataset")

    c1, c2, c3 = st.columns(3)

    c1.download_button(
        "Save JSON",
        data=dataset_json(data),
        file_name="custom_dataset.json",
        mime="application/json"
    )

    c2.download_button(
        "Save Excel",
        data=export_excel(data),
        file_name="custom_dataset.xlsx",
        mime=(
            "application/vnd.openxmlformats-"
            "officedocument.spreadsheetml.sheet"
        )
    )

    c3.download_button(
        "Save CSV bundle",
        data=export_csv_bundle(data),
        file_name="custom_dataset.zip",
        mime="application/zip"
    )

    st.success(
        "Your dataset is ready. Open Timetable Generator "
        "and select Active custom dataset."
    )


def dataset_page():

    st.title("Dataset Studio")

    st.caption(
        "Create, import, validate and manage scheduling "
        "requirements for any supported institution."
    )

    mode = st.radio(
        "Dataset management",
        [
            "Upload dataset",
            "Create or edit dataset",
            "Active dataset"
        ],
        horizontal=True
    )

    if mode == "Upload dataset":

        template_downloads()

        st.divider()

        upload_dataset_page()

    elif mode == "Create or edit dataset":

        manual_dataset_page()

    else:

        active_dataset_page()
        