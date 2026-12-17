import time

import streamlit as st

from ttsched.auth import (
    authenticate_user,
    register_user,
    get_user
)


def logout():

    for key in list(st.session_state):

        del st.session_state[key]

    st.rerun()


def authentication_page():

    left, center, right = st.columns([1, 2, 1])

    with center:

        st.markdown(
            """
            <div class="hero">
                <h1>SchedAI</h1>
                <p>Intelligent University Timetable Engine</p>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.caption(
            "Sign in to manage your private "
            "timetable library."
        )

        login_tab, register_tab = st.tabs([
            "Sign in",
            "Create account"
        ])

        with login_tab:

            with st.form(
                "login_form",
                clear_on_submit=True
            ):

                username = st.text_input(
                    "Username",
                    max_chars=30
                )

                password = st.text_input(
                    "Password",
                    type="password",
                    max_chars=72
                )

                login = st.form_submit_button(
                    "Sign in",
                    type="primary",
                    use_container_width=True
                )

            if login:

                now = time.monotonic()

                blocked_until = st.session_state.get(
                    "login_blocked_until", 0
                )

                if now < blocked_until:

                    st.error(
                        "Too many failed attempts. "
                        "Try again shortly."
                    )

                else:

                    user = authenticate_user(
                        username,
                        password
                    )

                    if user is None:

                        failures = st.session_state.get(
                            "login_failures", 0
                        ) + 1

                        st.session_state[
                            "login_failures"
                        ] = failures

                        if failures >= 5:

                            st.session_state[
                                "login_blocked_until"
                            ] = now + 30

                            st.session_state[
                                "login_failures"
                            ] = 0

                        st.error(
                            "Invalid username or password."
                        )

                    else:

                        for key in list(st.session_state):

                            del st.session_state[key]

                        st.session_state["auth_user"] = user

                        st.rerun()

        with register_tab:

            with st.form(
                "registration_form",
                clear_on_submit=True
            ):

                full_name = st.text_input(
                    "Full name",
                    max_chars=100
                )

                username = st.text_input(
                    "Choose username",
                    max_chars=30
                )

                password = st.text_input(
                    "Choose password",
                    type="password",
                    max_chars=72
                )

                confirmation = st.text_input(
                    "Confirm password",
                    type="password",
                    max_chars=72
                )

                st.caption(
                    "Use at least 8 characters. "
                    "A unique password is recommended."
                )

                register = st.form_submit_button(
                    "Create account",
                    use_container_width=True
                )

            if register:

                if password != confirmation:

                    st.error(
                        "Passwords do not match."
                    )

                else:

                    try:

                        register_user(
                            username,
                            full_name,
                            password
                        )

                        st.success(
                            "Account created successfully. "
                            "Open the Sign in tab to continue."
                        )

                    except ValueError as error:

                        st.error(str(error))

        st.divider()

        st.caption(
            "CS272 Artificial Intelligence Project | "
            "University Timetable Scheduling"
        )


def require_login():

    user = st.session_state.get("auth_user")

    if user is not None:

        current = get_user(user["id"])

        if current is not None:

            return current

        st.session_state.clear()

    authentication_page()

    st.stop()


def account_sidebar(user):

    st.divider()

    st.markdown("**Your account**")

    st.write(user["full_name"])

    st.caption(f"@{user['username']}")

    if st.button(
        "Sign out",
        use_container_width=True
    ):

        logout()