"""District Administrator dashboard."""

import pandas as pd
import streamlit as st

from modules.task_management import (
    get_district_assignments,
    get_district_task_monitoring_summary,
    get_task_evidence
)
from ui.components import _evidence_label, _status_label, kpi
from views.evidence import (
    _mark_new_evidence_as_submitted,
    render_evidence_card
)


def district_administrator_dashboard(user):

    _mark_new_evidence_as_submitted()

    flash = st.session_state.pop("admin_flash", None)

    if flash:
        getattr(st, flash[0])(flash[1])

    try:
        summary = get_district_task_monitoring_summary(user)
        assignments = get_district_assignments(user)
        evidence_records = get_task_evidence(user)
    except Exception as error:
        st.error(f"Unable to load district information: {error}")
        return

    col1, col2, col3, col4 = st.columns(4)

    kpi(col1, "Total Tasks", summary["total_tasks"])
    kpi(col2, "Total Assignments", summary["total_assignments"])
    kpi(col3, "In Progress", summary["in_progress_assignments"])
    kpi(col4, "Completed", summary["completed_assignments"])

    col5, col6, col7 = st.columns(3)

    kpi(col5, "Pending", summary["pending_assignments"])
    kpi(col6, "Unassigned", summary["unassigned_assignments"])
    kpi(col7, "Overdue", summary["overdue_assignments"])

    waiting = sum(
        1 for r in evidence_records
        if (r["evidence_status"] or "SUBMITTED") == "SUBMITTED"
    )

    if waiting:
        st.warning(
            f"{waiting} evidence file(s) are waiting for your review."
        )

    evidence_tab, assignments_tab = st.tabs(
        ["Evidence Verification", "District Assignments"]
    )

    # ---------------------------------------------
    # EVIDENCE VERIFICATION
    # ---------------------------------------------

    with evidence_tab:

        if not evidence_records:

            st.info("No evidence has been submitted yet.")

        else:

            filter_options = {
                "Waiting for review": "SUBMITTED",
                "Approved": "APPROVED",
                "Rejected": "REJECTED",
                "All": None
            }

            chosen_filter = st.selectbox(
                "Show",
                list(filter_options.keys()),
                key="admin_evidence_filter"
            )

            wanted = filter_options[chosen_filter]

            records = sorted(
                [
                    r for r in evidence_records
                    if wanted is None
                    or (r["evidence_status"] or "SUBMITTED") == wanted
                ],
                key=lambda r: r["update_id"],
                reverse=True
            )

            if not records:

                st.info("No evidence in this list.")

            else:

                list_col, detail_col = st.columns([1, 1.4])

                with list_col:

                    evidence_df = pd.DataFrame([
                        {
                            "Task": r["action_description"],
                            "Officer": r["uploaded_by"],
                            "Status": _evidence_label(r["evidence_status"])
                        }
                        for r in records
                    ])

                    event = st.dataframe(
                        evidence_df,
                        hide_index=True,
                        width="stretch",
                        on_select="rerun",
                        selection_mode="single-row",
                        key=f"admin_evidence_table_{chosen_filter}"
                    )

                    st.caption("Click a row to open it.")

                chosen = event.selection.rows

                record = records[
                    min(chosen[0] if chosen else 0, len(records) - 1)
                ]

                status = record["evidence_status"] or "SUBMITTED"

                with detail_col:

                    render_evidence_card(user, record, "review", "da")

    # ---------------------------------------------
    # DISTRICT ASSIGNMENTS
    # ---------------------------------------------

    with assignments_tab:

        if not assignments:

            st.info("No assignments found for your district.")

        else:

            status_filter = st.selectbox(
                "Status",
                ["All Statuses", "UNASSIGNED", "PENDING",
                 "IN_PROGRESS", "COMPLETED"],
                format_func=lambda s: s.replace("_", " ").title(),
                key="admin_assignment_status"
            )

            shown = [
                a for a in assignments
                if status_filter == "All Statuses"
                or a["status"] == status_filter
            ]

            st.caption(
                f"Showing {len(shown)} of {len(assignments)} assignments"
            )

            if shown:

                st.dataframe(
                    pd.DataFrame([
                        {
                            "Task": a["action_description"],
                            "Government Order": a["document_title"],
                            "Officer": a["assigned_officer"] or "Not assigned",
                            "Due Date": str(a["due_date"]) if a["due_date"] else "Not specified",
                            "Status": _status_label(a["status"])
                        }
                        for a in shown
                    ]),
                    hide_index=True,
                    width="stretch"
                )
