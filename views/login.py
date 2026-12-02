"""The login page."""

import streamlit as st

from modules.authentication import authenticate_user
from ui.theme import login_hero


def render_login_page():

    _left, _centre, _right = st.columns([1, 1.1, 1])

    with _centre:

        login_hero()

        with st.form("login_form"):

            email = st.text_input("Email Address")

            password = st.text_input(
                "Password",
                type="password"
            )

            login_button = st.form_submit_button(
                "Login",
                type="primary",
                width="stretch"
            )

            if login_button:

                try:

                    user = authenticate_user(email, password)

                    if user:

                        st.session_state.user = user
                        st.session_state.show_user_management = False
                        st.session_state.show_document_upload = False
                        st.session_state.show_document_list = False
                        st.session_state.show_ai_review = False
                        st.session_state.show_assignment_management = False

                        st.rerun()

                    else:

                        st.error(
                            "Invalid email or password, "
                            "or your account is inactive."
                        )

                except Exception as e:

                    st.error(f"Login failed: {e}")
