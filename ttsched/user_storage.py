import streamlit as st

from ttsched import storage


def current_user_id():

    user = st.session_state.get("auth_user")

    if not user:

        raise PermissionError(
            "You must sign in first."
        )

    return user["id"]


def save_timetable(
    name,
    result,
    parent_id=None
):

    return storage.save_timetable(
        name,
        result,
        parent_id=parent_id,
        owner_id=current_user_id()
    )


def list_timetables(search=""):

    return storage.list_timetables(
        search,
        owner_id=current_user_id()
    )


def load_timetable(timetable_id):

    return storage.load_timetable(
        timetable_id,
        owner_id=current_user_id()
    )


def rename_timetable(timetable_id, name):

    return storage.rename_timetable(
        timetable_id,
        name,
        owner_id=current_user_id()
    )


def delete_timetable(timetable_id):

    return storage.delete_timetable(
        timetable_id,
        owner_id=current_user_id()
    )


def import_backup(content):

    return storage.import_backup(
        content,
        owner_id=current_user_id()
    )


init_storage = storage.init_storage

evaluate_result = storage.evaluate_result

export_backup = storage.export_backup