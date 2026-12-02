"""The logged-in screen: sidebar navigation and page routing."""

import streamlit as st

from services.tracking import _unread_count, run_deadline_checks
from ui.theme import sidebar_brand
from views.ai_review import ai_review_page
from views.alerts import alerts_page, render_notification_bell
from views.assignments import assignment_management_page
from views.audit_log import audit_log_page
from views.dashboard import show_dashboard
from views.documents import document_list_page, document_upload_page
from views.user_management import user_management_page


def render_logged_in_app():

    user = st.session_state.user


    # ---------------------------------------------
    # STATE ADMINISTRATOR SIDEBAR NAVIGATION
    # ---------------------------------------------

    if user["role_name"] == "State Administrator":

        with st.sidebar:

            sidebar_brand("State Administrator")

            nav_items = {
                "Dashboard": ":material/dashboard:",
                "User Management": ":material/manage_accounts:",
                "Upload Documents": ":material/upload_file:",
                "Document Library": ":material/folder_open:",
                "AI Review & Approval": ":material/fact_check:",
                "Task Assignments": ":material/assignment_ind:",
                "Alerts": ":material/notifications:",
                "Audit Log": ":material/history:"
            }

            if "nav_page" not in st.session_state:
                st.session_state.nav_page = "Dashboard"

            alert_count = _unread_count(user["user_id"])

            for nav_number, (nav_name, nav_icon) in enumerate(nav_items.items()):

                if st.button(
                    (
                        f"Alerts ({alert_count})"
                        if nav_name == "Alerts" and alert_count
                        else nav_name
                    ),
                    icon=nav_icon,
                    key=f"nav_{nav_number}",
                    type=(
                        "primary"
                        if st.session_state.nav_page == nav_name
                        else "secondary"
                    ),
                    width="stretch"
                ):
                    st.session_state.nav_page = nav_name
                    st.rerun()

            selected_page = st.session_state.nav_page

            st.divider()

            if st.button("Logout", icon=":material/logout:", key="sidebar_logout", width="stretch"):

                st.session_state.user = None
                st.session_state.show_user_management = False
                st.session_state.show_document_upload = False
                st.session_state.show_document_list = False
                st.session_state.show_ai_review = False
                st.session_state.show_assignment_management = False

                st.rerun()

        st.session_state.show_user_management = (
            selected_page == "User Management"
        )

        st.session_state.show_document_upload = (
            selected_page == "Upload Documents"
        )

        st.session_state.show_document_list = (
            selected_page == "Document Library"
        )

        st.session_state.show_ai_review = (
            selected_page == "AI Review & Approval"
        )

        st.session_state.show_assignment_management = (
            selected_page == "Task Assignments"
        )



    run_deadline_checks()

    render_notification_bell(user)

    # ---------------------------------------------
    # USER MANAGEMENT PAGE
    # ---------------------------------------------

    if (
        user["role_name"] == "State Administrator"
        and st.session_state.show_user_management
    ):

        user_management_page(user)

    # ---------------------------------------------
    # DOCUMENT UPLOAD PAGE
    # ---------------------------------------------

    elif (
        user["role_name"] == "State Administrator"
        and st.session_state.show_document_upload
    ):

        document_upload_page(user)

    # ---------------------------------------------
    # DOCUMENT LIST PAGE
    # ---------------------------------------------

    elif (
        user["role_name"] == "State Administrator"
        and st.session_state.show_document_list
    ):

        document_list_page(user)

    # ---------------------------------------------
    # AI REVIEW PAGE
    # ---------------------------------------------

    elif (
        user["role_name"] == "State Administrator"
        and st.session_state.show_ai_review
    ):

        ai_review_page(user)

    # ---------------------------------------------
    # ASSIGNMENT MANAGEMENT PAGE
    # ---------------------------------------------

    elif (
        user["role_name"] == "State Administrator"
        and st.session_state.show_assignment_management
    ):

        assignment_management_page(user)

    # ---------------------------------------------
    # ALERTS PAGE
    # ---------------------------------------------
    elif (
        user["role_name"] == "State Administrator"
        and selected_page == "Alerts"
    ):
        alerts_page(user)

    # ---------------------------------------------
    # AUDIT LOG PAGE
    # ---------------------------------------------
    elif (
        user["role_name"] == "State Administrator"
        and selected_page == "Audit Log"
    ):
        audit_log_page(user)

    # ---------------------------------------------
    # ROLE DASHBOARD
    # ---------------------------------------------

    else:

        show_dashboard(user)

    if user["role_name"] != "State Administrator":

        st.divider()

        # ---------------------------------------------
        # LOGOUT
        # ---------------------------------------------

        if st.button("Logout"):

            st.session_state.user = None
            st.session_state.show_user_management = False
            st.session_state.show_document_upload = False
            st.session_state.show_document_list = False
            st.session_state.show_ai_review = False
            st.session_state.show_assignment_management = False

            st.rerun()
