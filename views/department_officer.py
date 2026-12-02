"""Department Officer dashboard (read-only monitoring)."""

import pandas as pd
from sqlalchemy import text
import streamlit as st

from database.connection import engine
from modules.authorization import require_role
from modules.task_management import get_task_evidence
from ui.components import _evidence_label, _status_label, kpi
from views.evidence import _mark_new_evidence_as_submitted


def _get_department_assignments(user):
    """All task assignments of the officer's department, in every district."""

    require_role(user, ["Department Officer"])

    query = text("""
        SELECT
            ta.assignment_id,
            ta.status,
            ta.due_date,
            d.district_name,
            t.action_description,
            doc.title AS document_title,
            u.full_name AS assigned_officer
        FROM task_assignments ta
        JOIN districts d
            ON ta.district_id = d.district_id
        JOIN tasks t
            ON ta.task_id = t.task_id
        JOIN documents doc
            ON t.document_id = doc.document_id
        LEFT JOIN users u
            ON ta.assigned_user_id = u.user_id
        WHERE ta.department_id = :department_id
        ORDER BY d.district_name, ta.task_id
    """)

    with engine.connect() as conn:
        rows = conn.execute(
            query,
            {"department_id": user["department_id"]}
        ).mappings().all()

    return [dict(row) for row in rows]


def department_officer_dashboard(user):

    import altair as alt

    _mark_new_evidence_as_submitted()

    try:

        assignments = _get_department_assignments(user)

        evidence_records = get_task_evidence(user)

        with engine.connect() as conn:
            department_name = conn.execute(
                text("""
                    SELECT department_name
                    FROM departments
                    WHERE department_id = :d
                """),
                {"d": user["department_id"]}
            ).scalar_one_or_none()

    except Exception as error:

        st.error(f"Unable to load department information: {error}")
        return

    st.caption(
        f"Monitoring {department_name or 'your department'} tasks "
        "across all districts."
    )

    if not assignments:

        st.info(
            "No tasks have been assigned for your department yet."
        )
        return

    # ---------------------------------------------
    # SUMMARY CARDS
    # ---------------------------------------------

    today = pd.Timestamp.today().normalize()

    def count_status(name):
        return sum(1 for a in assignments if a["status"] == name)

    def is_overdue(a):
        due = pd.to_datetime(a["due_date"], errors="coerce")
        return bool(
            pd.notna(due) and due < today and a["status"] != "COMPLETED"
        )

    overdue_count = sum(1 for a in assignments if is_overdue(a))

    waiting_count = sum(
        1 for r in evidence_records
        if (r["evidence_status"] or "SUBMITTED") == "SUBMITTED"
    )

    col1, col2, col3, col4 = st.columns(4)

    kpi(col1, "Total Assignments", len(assignments))
    kpi(col2, "In Progress", count_status("IN_PROGRESS"))
    kpi(col3, "Completed", count_status("COMPLETED"))
    kpi(col4, "Overdue", overdue_count)

    col5, col6, col7 = st.columns(3)

    kpi(col5, "Unassigned", count_status("UNASSIGNED"))
    kpi(col6, "Pending", count_status("PENDING"))
    kpi(col7, "Evidence Waiting Review", waiting_count)

    overview_tab, tasks_tab, evidence_tab = st.tabs(
        ["Overview", "Assignments", "Evidence"]
    )

    status_labels = {
        "COMPLETED": "Completed",
        "IN_PROGRESS": "In Progress",
        "PENDING": "Pending",
        "UNASSIGNED": "Unassigned"
    }

    status_colors = {
        "Completed": "#1E9E5A",
        "In Progress": "#1F6FEB",
        "Pending": "#F2A33A",
        "Unassigned": "#9AA5B8"
    }

    # ---------------------------------------------
    # OVERVIEW
    # ---------------------------------------------

    with overview_tab:

        left, right = st.columns([1, 1.6])

        counts = {
            label: count_status(raw)
            for raw, label in status_labels.items()
        }

        total_counted = sum(counts.values())

        with left:

            st.markdown("**Implementation Overview**")

            if total_counted == 0:

                st.info("No task progress to show yet.")

            else:

                donut_df = pd.DataFrame({
                    "Status": list(counts.keys()),
                    "Count": list(counts.values())
                })

                donut = alt.Chart(donut_df).mark_arc(
                    innerRadius=70
                ).encode(
                    theta="Count:Q",
                    color=alt.Color(
                        "Status:N",
                        scale=alt.Scale(
                            domain=list(status_colors.keys()),
                            range=list(status_colors.values())
                        ),
                        legend=alt.Legend(title=None, orient="bottom")
                    ),
                    tooltip=["Status", "Count"]
                )

                percent_done = round(
                    counts["Completed"] * 100 / total_counted
                )

                centre_text = alt.Chart(
                    pd.DataFrame({"t": [f"{percent_done}%"]})
                ).mark_text(
                    size=28, fontWeight="bold", color="#0F1B33"
                ).encode(text="t:N")

                st.altair_chart(
                    alt.layer(donut, centre_text).properties(height=280),
                    width="stretch"
                )

                st.caption("Share of assignments completed")

        with right:

            st.markdown("**District-wise Progress**")

            district_rows = [
                {
                    "District": a["district_name"],
                    "Status": status_labels.get(a["status"], a["status"])
                }
                for a in assignments
            ]

            district_df = (
                pd.DataFrame(district_rows)
                .groupby(["District", "Status"])
                .size()
                .reset_index(name="Count")
            )

            bars = alt.Chart(district_df).mark_bar().encode(
                y=alt.Y("District:N", title=None, sort="-x"),
                x=alt.X("Count:Q", title="Assignments"),
                color=alt.Color(
                    "Status:N",
                    scale=alt.Scale(
                        domain=list(status_colors.keys()),
                        range=list(status_colors.values())
                    ),
                    legend=alt.Legend(title=None, orient="top")
                ),
                tooltip=["District", "Status", "Count"]
            ).properties(
                height=max(280, district_df["District"].nunique() * 22)
            )

            st.altair_chart(bars, width="stretch")

    # ---------------------------------------------
    # ASSIGNMENTS
    # ---------------------------------------------

    with tasks_tab:

        search_col, district_col, status_col = st.columns([2, 1, 1])

        search_text = search_col.text_input(
            "Search",
            placeholder="Search by task or government order...",
            key="dept_task_search"
        ).strip().lower()

        selected_district = district_col.selectbox(
            "District",
            ["All Districts"] + sorted(
                set(a["district_name"] for a in assignments)
            ),
            key="dept_task_district"
        )

        selected_status = status_col.selectbox(
            "Status",
            ["All Statuses", "UNASSIGNED", "PENDING",
             "IN_PROGRESS", "COMPLETED"],
            format_func=lambda s: s.replace("_", " ").title(),
            key="dept_task_status"
        )

        shown = [
            a for a in assignments
            if (
                not search_text
                or search_text in str(a["action_description"]).lower()
                or search_text in str(a["document_title"]).lower()
            )
            and (
                selected_district == "All Districts"
                or a["district_name"] == selected_district
            )
            and (
                selected_status == "All Statuses"
                or a["status"] == selected_status
            )
        ]

        st.caption(
            f"Showing {len(shown)} of {len(assignments)} assignments"
        )

        if shown:

            tasks_df = pd.DataFrame([
                {
                    "Task": a["action_description"],
                    "District": a["district_name"],
                    "Officer": a["assigned_officer"] or "Not assigned",
                    "Due Date": str(a["due_date"]) if a["due_date"] else "Not specified",
                    "Status": _status_label(a["status"])
                }
                for a in shown
            ])

            st.dataframe(tasks_df, hide_index=True, width="stretch")

            st.download_button(
                "Export list (CSV)",
                data=tasks_df.to_csv(index=False).encode("utf-8"),
                file_name="department_assignments.csv",
                mime="text/csv"
            )

        else:

            st.info("No assignments match your filters.")

    # ---------------------------------------------
    # EVIDENCE
    # ---------------------------------------------

    with evidence_tab:

        if not evidence_records:

            st.info("No evidence has been submitted yet.")

        else:

            def evidence_count(name):
                return sum(
                    1 for r in evidence_records
                    if (r["evidence_status"] or "SUBMITTED") == name
                )

            e1, e2, e3 = st.columns(3)

            kpi(e1, "Waiting for review", evidence_count("SUBMITTED"))
            kpi(e2, "Approved", evidence_count("APPROVED"))
            kpi(e3, "Rejected", evidence_count("REJECTED"))

            district_by_assignment = {
                a["assignment_id"]: a["district_name"] for a in assignments
            }

            filter_options = {
                "All": None,
                "Waiting for review": "SUBMITTED",
                "Approved": "APPROVED",
                "Rejected": "REJECTED"
            }

            chosen_filter = st.selectbox(
                "Show",
                list(filter_options.keys()),
                key="dept_evidence_filter"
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

            if records:

                st.dataframe(
                    pd.DataFrame([
                        {
                            "Task": r["action_description"],
                            "District": district_by_assignment.get(
                                r["assignment_id"], "-"
                            ),
                            "Officer": r["uploaded_by"],
                            "Status": _evidence_label(r["evidence_status"]),
                            "Review Remarks": r["review_remarks"] or "-"
                        }
                        for r in records
                    ]),
                    hide_index=True,
                    width="stretch"
                )

            else:

                st.info("No evidence in this list.")
