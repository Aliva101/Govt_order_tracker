"""Chooses the right dashboard for the logged-in role."""

import streamlit as st

from views.department_officer import department_officer_dashboard
from views.district_admin import district_administrator_dashboard
from views.officer import district_department_officer_dashboard
from views.state_admin import state_admin_dashboard


def show_dashboard(user):

    role = user["role_name"]

    if role not in (
        "State Administrator",
        "Department Officer",
        "District Department Officer",
        "District Administrator"
    ):

        st.subheader(f"Welcome, {user['full_name']}")
        st.write(f"**Role:** {role}")
        st.write(f"**Email:** {user['email']}")

        st.divider()

    # ---------------------------------------------
    # STATE ADMINISTRATOR
    # ---------------------------------------------

    
    # ---------------------------------------------
    # STATE ADMINISTRATOR DASHBOARD
    # ---------------------------------------------

    if role == "State Administrator":

        state_admin_dashboard(user)

    # ---------------------------------------------
    # DISTRICT DEPARTMENT OFFICER
    # ---------------------------------------------

    elif role == "District Department Officer":

        st.title(f"Welcome, {user['full_name']}")

        st.caption(
            "Update progress on your assigned tasks and submit evidence."
        )

        district_department_officer_dashboard(user)

    # ---------------------------------------------
    # DISTRICT ADMINISTRATOR
    # ---------------------------------------------

    elif role == "District Administrator":

        st.title(f"Welcome, {user['full_name']}")

        st.caption(
            "Monitor government order implementation and verify evidence "
            "in your district."
        )

        district_administrator_dashboard(user)

    # ---------------------------------------------
    # FIELD OFFICER
    # ---------------------------------------------

    elif role == "Field Officer":

        st.header("Field Officer Dashboard")

        st.write(
            "View assigned tasks and submit progress updates."
        )

    elif role == "Department Officer":

        st.title(f"Welcome, {user['full_name']}")

        department_officer_dashboard(user)

    else:

        st.error("Unknown user role.")
