"""Task Assignments page (State Administrator)."""

import pandas as pd
import streamlit as st

from modules.task_management import (
    assign_task_to_officer,
    get_all_task_assignments,
    get_eligible_officers_for_assignment
)
from services.tracking import _short, log_audit, notify
from ui.components import _status_label, kpi


def assignment_management_page(user):

    st.title("Task Assignments")

    st.caption(
        "Monitor district-wise task distribution and assign tasks "
        "to eligible officers"
    )

    try:

        assignments = get_all_task_assignments(user)

        if not assignments:
            st.info("No task assignments found.")
            return

        # ---------------------------------------------
        # SUMMARY CARDS
        # ---------------------------------------------

        total = len(assignments)

        def count_status(name):
            return sum(1 for a in assignments if a["status"] == name)

        col1, col2, col3, col4, col5 = st.columns(5)

        kpi(col1, "Total Assignments", total)
        kpi(col2, "Unassigned", count_status("UNASSIGNED"))
        kpi(col3, "Pending", count_status("PENDING"))
        kpi(col4, "In Progress", count_status("IN_PROGRESS"))
        kpi(col5, "Completed", count_status("COMPLETED"))

        # ---------------------------------------------
        # SEARCH AND FILTERS
        # ---------------------------------------------

        search_col, district_col, status_col = st.columns([2, 1, 1])

        search_text = search_col.text_input(
            "Search",
            placeholder="Search by task or government order..."
        ).strip().lower()

        districts = sorted(set(
            a["district_name"] for a in assignments
            if a.get("district_name")
        ))

        selected_district = district_col.selectbox(
            "District",
            ["All Districts"] + districts
        )

        selected_status = status_col.selectbox(
            "Status",
            ["All Statuses", "UNASSIGNED", "PENDING",
             "IN_PROGRESS", "COMPLETED"],
            format_func=lambda s: s.replace("_", " ").title()
        )

        filtered = assignments.copy()

        if search_text:
            filtered = [
                a for a in filtered
                if search_text in str(a.get("action_description", "")).lower()
                or search_text in str(a.get("document_title", "")).lower()
            ]

        if selected_district != "All Districts":
            filtered = [
                a for a in filtered
                if a.get("district_name") == selected_district
            ]

        if selected_status != "All Statuses":
            filtered = [
                a for a in filtered
                if a.get("status") == selected_status
            ]

        if not filtered:
            st.info("No assignments match your filters.")
            return

        # ---------------------------------------------
        # TABLE (click a row to open it)
        # ---------------------------------------------

        page_size = 10

        total_pages = (len(filtered) + page_size - 1) // page_size

        info_col, page_col = st.columns([3, 1])

        info_col.caption(
            f"Showing {len(filtered)} of {total} assignments"
        )

        current_page = page_col.selectbox(
            "Page",
            options=list(range(1, total_pages + 1)),
            format_func=lambda p: f"Page {p} of {total_pages}",
            key="assignment_table_page",
            label_visibility="collapsed"
        )

        start_index = (current_page - 1) * page_size

        page_records = filtered[start_index:start_index + page_size]

        assignment_df = pd.DataFrame([
            {
                "Task": a["action_description"],
                "District": a["district_name"],
                "Department": a["department_name"],
                "Due Date": str(a["due_date"]) if a["due_date"] else "Not specified",
                "Officer": a.get("assigned_officer") or "Not assigned",
                "Status": _status_label(a["status"])
            }
            for a in page_records
        ])

        event = st.dataframe(
            assignment_df,
            hide_index=True,
            width="stretch",
            on_select="rerun",
            selection_mode="single-row",
            key=f"assignment_table_{current_page}"
        )

        chosen_rows = event.selection.rows

        if not chosen_rows:
            st.caption("Click a row to see details and assign an officer.")
            return

        assignment = page_records[min(chosen_rows[0], len(page_records) - 1)]

        # ---------------------------------------------
        # DETAILS AND OFFICER ASSIGNMENT
        # ---------------------------------------------

        with st.container(border=True):

            st.subheader("Assignment Details")

            col1, col2 = st.columns(2)

            with col1:
                st.write("**Task:**", assignment["action_description"])
                st.write("**District:**", assignment["district_name"])
                st.write("**Department:**", assignment["department_name"])

            with col2:
                st.write("**Government Order:**", assignment["document_title"])
                st.write(
                    "**Due Date:**",
                    assignment["due_date"] or "Not specified"
                )
                st.write("**Status:**", _status_label(assignment["status"]))

            st.write(
                "**Assigned Officer:**",
                assignment.get("assigned_officer") or "Not assigned"
            )

            if assignment["status"] == "UNASSIGNED":

                eligible_officers = get_eligible_officers_for_assignment(
                    user,
                    assignment["assignment_id"]
                )

                if eligible_officers:

                    officer_options = {
                        officer["full_name"]: officer["user_id"]
                        for officer in eligible_officers
                    }

                    selected_officer = st.selectbox(
                        "Choose District Department Officer",
                        options=list(officer_options.keys()),
                        key=f"officer_select_{assignment['assignment_id']}"
                    )

                    if st.button(
                        "Assign Officer",
                        type="primary",
                        key=f"assign_{assignment['assignment_id']}"
                    ):

                        result = assign_task_to_officer(
                            user,
                            assignment["assignment_id"],
                            officer_options[selected_officer]
                        )

                        log_audit(
                            user, "TASK_ASSIGNED", "assignment",
                            assignment["assignment_id"],
                            f"Assigned to {selected_officer}"
                        )

                        notify(
                            [officer_options[selected_officer]], "TASK",
                            "New task assigned: "
                            f"\"{_short(assignment['action_description'])}\" "
                            f"({assignment['district_name']})",
                            assignment["assignment_id"]
                        )

                        st.success(result)

                        st.rerun()

                else:

                    st.warning(
                        "No active District Department Officer is available "
                        "for this district and department."
                    )

            else:

                st.info("This assignment has already been allocated.")

    except Exception as e:

        st.error(f"Unable to load assignment management page: {e}")
