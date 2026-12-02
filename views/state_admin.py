"""State Administrator dashboard."""

import pandas as pd
import streamlit as st

from modules.document_management import get_all_documents
from modules.extraction_management import get_pending_extractions
from modules.task_management import (
    get_all_task_assignments,
    get_task_evidence,
    get_task_monitoring_summary
)
from services.lookups import get_district_options
from services.tracking import _load_alerts, _short, _unread_count
from ui.components import (
    _esc,
    _evidence_label,
    greeting,
    html_table,
    kpi,
    pill,
    progress_row,
    status_pill
)
from views.alerts import _alert_cards_html


def _go_to(page):
    st.session_state.nav_page = page
    st.rerun()


def _today():
    return pd.Timestamp.today().normalize()


def _is_overdue(assignment):

    due = pd.to_datetime(assignment.get("due_date"), errors="coerce")

    return bool(
        pd.notna(due)
        and due < _today()
        and str(assignment.get("status") or "").upper() != "COMPLETED"
    )


def _district_performance(assignments):

    stats = {}

    for a in assignments:

        name = a.get("district_name") or "-"

        s = stats.setdefault(name, {
            "total": 0, "COMPLETED": 0, "IN_PROGRESS": 0,
            "PENDING": 0, "UNASSIGNED": 0, "overdue": 0
        })

        s["total"] += 1

        status = str(a.get("status") or "").upper()

        if status in s:
            s[status] += 1

        if _is_overdue(a):
            s["overdue"] += 1

    rows = []

    for name, s in stats.items():

        pct = round(s["COMPLETED"] * 100 / s["total"]) if s["total"] else 0

        if s["total"] and s["COMPLETED"] == s["total"]:
            label, tone = "Completed", "green"
        elif s["overdue"] and pct < 50:
            label, tone = "Escalate", "red"
        elif s["overdue"] or s["UNASSIGNED"]:
            label, tone = "Monitor", "orange"
        else:
            label, tone = "On track", "blue"

        rows.append({"name": name, "pct": pct, "label": label, "tone": tone, **s})

    rows.sort(key=lambda r: (-r["overdue"], r["pct"], r["name"]))

    return rows


def _order_progress(assignments):

    groups = {}

    for a in assignments:

        title = a.get("document_title") or "Untitled order"

        g = groups.setdefault(title, {"total": 0, "done": 0, "overdue": 0})

        g["total"] += 1

        if str(a.get("status") or "").upper() == "COMPLETED":
            g["done"] += 1

        if _is_overdue(a):
            g["overdue"] += 1

    result = []

    for title, g in groups.items():

        pct = round(g["done"] * 100 / g["total"]) if g["total"] else 0

        if g["done"] == g["total"]:
            label, tone, colour = "Completed", "green", "#1E9E5A"
        elif g["overdue"]:
            label, tone, colour = "Delayed", "red", "#DC2626"
        elif pct >= 50:
            label, tone, colour = "On Track", "green", "#1E9E5A"
        else:
            label, tone, colour = "In Progress", "orange", "#F2A33A"

        result.append({
            "title": title, "pct": pct, "label": label,
            "tone": tone, "colour": colour, "overdue": g["overdue"]
        })

    result.sort(key=lambda r: (-r["overdue"], r["pct"], r["title"]))

    return result[:6]


def state_admin_dashboard(user):

    import altair as alt

    st.title(greeting(user["full_name"]))

    st.caption("Government Order Management Dashboard")

    try:
        summary = get_task_monitoring_summary(user)
        assignments = get_all_task_assignments(user)
        evidence_records = get_task_evidence(user)
    except Exception as error:
        st.error(f"Unable to load the dashboard: {error}")
        return

    total_assignments = summary["total_assignments"]
    completed = summary["completed_assignments"]
    percent_done = (
        round(completed * 100 / total_assignments) if total_assignments else 0
    )
    district_count = len({
        a.get("district_name") for a in assignments if a.get("district_name")
    })
    waiting_evidence = sum(
        1 for r in evidence_records
        if (r.get("evidence_status") or "SUBMITTED") == "SUBMITTED"
    )

    c1, c2, c3, c4, c5 = st.columns(5)

    kpi(c1, "Total Tasks", summary["total_tasks"],
        sub=f"across {district_count} district(s)")
    kpi(c2, "Total Assignments", total_assignments, sub="district-wise")
    kpi(c3, "Completed", completed, sub=f"{percent_done}% completion")
    kpi(c4, "In Progress", summary["in_progress_assignments"], sub="active")
    kpi(c5, "Overdue", summary["overdue_assignments"], sub="past due date")

    st.markdown('<div style="height:.5rem"></div>', unsafe_allow_html=True)

    d1, d2, d3 = st.columns(3)

    kpi(d1, "Pending", summary["pending_assignments"], sub="not started")
    kpi(d2, "Awaiting Assignment", summary["unassigned_assignments"],
        sub="need an officer")
    kpi(d3, "Evidence Waiting Review", waiting_evidence,
        sub="with district administrators")

    st.markdown('<div style="height:.4rem"></div>', unsafe_allow_html=True)

    overview_tab, evidence_tab = st.tabs(
        ["Overview", "Evidence Monitoring"]
    )

    status_colors = {
        "Completed": "#1E9E5A",
        "In Progress": "#1F6FEB",
        "Pending": "#F2A33A"
    }

    status_labels = {
        "COMPLETED": "Completed",
        "IN_PROGRESS": "In Progress",
        "PENDING": "Pending"
    }

    # ---------------------------------------------
    # OVERVIEW
    # ---------------------------------------------

    with overview_tab:

        left, right = st.columns([1, 1.6])

        with left:

            with st.container(border=True):

                st.markdown(
                    '<div class="panel-title">Implementation Overview</div>'
                    '<div class="panel-sub">Assignments by status</div>',
                    unsafe_allow_html=True
                )

                counts = {
                    "Completed": summary["completed_assignments"],
                    "In Progress": summary["in_progress_assignments"],
                    "Pending": summary["pending_assignments"]
                }

                total_counted = sum(counts.values())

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

                    centre_text = alt.Chart(
                        pd.DataFrame({
                            "t": [f"{round(counts['Completed'] * 100 / total_counted)}%"]
                        })
                    ).mark_text(
                        size=28, fontWeight="bold", color="#0F1B33"
                    ).encode(text="t:N")

                    st.altair_chart(
                        alt.layer(donut, centre_text).properties(height=260),
                        width="stretch"
                    )

        with right:

            with st.container(border=True):

                st.markdown(
                    '<div class="panel-title">District-wise Progress</div>'
                    '<div class="panel-sub">Completed, in progress and pending '
                    'assignments in each district</div>',
                    unsafe_allow_html=True
                )

                rows = [
                    {
                        "District": a["district_name"],
                        "Status": status_labels[str(a.get("status") or "").upper()]
                    }
                    for a in assignments
                    if str(a.get("status") or "").upper() in status_labels
                ]

                if rows:

                    district_df = (
                        pd.DataFrame(rows)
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
                        height=max(260, district_df["District"].nunique() * 22)
                    )

                    st.altair_chart(bars, width="stretch")

                else:

                    st.info("No district assignments to show yet.")

        order_col, alert_col = st.columns([1.5, 1])

        with order_col:

            with st.container(border=True):

                st.markdown(
                    '<div class="panel-title">Progress by Government Order</div>'
                    '<div class="panel-sub">Share of assignments completed '
                    'for each order</div>',
                    unsafe_allow_html=True
                )

                orders = _order_progress(assignments)

                if orders:

                    st.markdown(
                        "".join(
                            progress_row(
                                o["title"], o["pct"], o["colour"],
                                pill(o["label"], o["tone"])
                            )
                            for o in orders
                        ),
                        unsafe_allow_html=True
                    )

                else:

                    st.info("No orders to show yet.")

        with alert_col:

            with st.container(border=True):

                unread = _unread_count(user["user_id"])

                st.markdown(
                    '<div class="panel-title">Quick Alerts '
                    + (pill(f"{unread} new", "red") if unread else "")
                    + '</div><div class="panel-sub">Latest reminders and '
                    'escalations</div>',
                    unsafe_allow_html=True
                )

                alerts = _load_alerts(user, 3)

                if alerts:
                    st.markdown(_alert_cards_html(alerts), unsafe_allow_html=True)
                else:
                    st.caption("No alerts yet.")

                if st.button(
                    "View all alerts",
                    key="dash_view_alerts",
                    width="stretch"
                ):
                    _go_to("Alerts")

        with st.container(border=True):

            performance = _district_performance(assignments)

            st.markdown(
                '<div class="panel-title">District Performance</div>'
                '<div class="panel-sub">Districts needing attention are '
                'listed first</div>',
                unsafe_allow_html=True
            )

            if performance:

                table_rows = []

                for r in performance[:10]:

                    overdue_cell = (
                        f'<b style="color:#B53030">{r["overdue"]}</b>'
                        if r["overdue"] else '<span style="color:#8A97AD">0</span>'
                    )

                    bar = (
                        '<div style="display:flex;align-items:center;gap:.5rem">'
                        '<div class="pbar" style="width:80px"><span style="width:'
                        f'{r["pct"]}%;background:#1E9E5A"></span></div>{r["pct"]}%</div>'
                    )

                    table_rows.append([
                        f'<b>{_esc(r["name"])}</b>', r["total"], r["COMPLETED"],
                        r["IN_PROGRESS"], r["PENDING"], r["UNASSIGNED"],
                        overdue_cell, bar, pill(r["label"], r["tone"])
                    ])

                st.markdown(
                    html_table(
                        ["District", "Total", "Completed", "In Progress",
                         "Pending", "Unassigned", "Overdue", "Completion",
                         "Status"],
                        table_rows
                    ),
                    unsafe_allow_html=True
                )

                if len(performance) > 10:
                    st.caption(
                        f"Showing 10 of {len(performance)} districts. "
                        "Open Task Assignments to see all of them."
                    )

            else:

                st.info("No district data to show yet.")

        docs_col, action_col = st.columns([1.5, 1])

        with docs_col:

            with st.container(border=True):

                st.markdown(
                    '<div class="panel-title">Recent Documents</div>',
                    unsafe_allow_html=True
                )

                try:
                    recent = get_all_documents(user)[:3]
                except Exception:
                    recent = []

                if recent:

                    rows_html = "".join(
                        '<div class="row"><span class="k" style="min-width:0">'
                        f'📄 {_esc(_short(doc["title"], 60))}</span>'
                        f'<span class="v">{status_pill(doc["processing_status"])}'
                        '</span></div>'
                        for doc in recent
                    )

                    st.markdown(
                        f'<div class="proof">{rows_html}</div>',
                        unsafe_allow_html=True
                    )

                else:

                    st.caption("No documents uploaded yet.")

                if st.button(
                    "View all documents",
                    key="dash_view_docs",
                    width="stretch"
                ):
                    _go_to("Document Library")

        with action_col:

            with st.container(border=True):

                st.markdown(
                    '<div class="panel-title">Quick Actions</div>'
                    '<div class="panel-sub">Jump to the next job</div>',
                    unsafe_allow_html=True
                )

                try:
                    pending_reviews = len(get_pending_extractions(user))
                except Exception:
                    pending_reviews = 0

                if st.button(
                    "Upload a document",
                    key="dash_upload",
                    width="stretch"
                ):
                    _go_to("Upload Documents")

                if st.button(
                    f"Review pending extractions ({pending_reviews})",
                    key="dash_review",
                    width="stretch"
                ):
                    _go_to("AI Review & Approval")

                if st.button(
                    f"Assign officers ({summary['unassigned_assignments']})",
                    key="dash_assign",
                    width="stretch"
                ):
                    _go_to("Task Assignments")

    # ---------------------------------------------
    # EVIDENCE MONITORING
    # ---------------------------------------------

    with evidence_tab:

        try:
            district_names = {
                district_id: name
                for name, district_id in get_district_options().items()
            }
        except Exception:
            district_names = {}

        def district_label(district_id):
            return district_names.get(district_id, str(district_id))

        def count_evidence(name):
            return sum(
                1 for r in evidence_records
                if (r.get("evidence_status") or "SUBMITTED") == name
            )

        e1, e2, e3, e4 = st.columns(4)

        kpi(e1, "Total Evidence", len(evidence_records))
        kpi(e2, "Pending Review", count_evidence("SUBMITTED"))
        kpi(e3, "Approved", count_evidence("APPROVED"))
        kpi(e4, "Rejected", count_evidence("REJECTED"))

        st.markdown('<div style="height:.5rem"></div>', unsafe_allow_html=True)

        if not evidence_records:

            st.info("No evidence has been submitted yet.")

        else:

            with st.container(border=True):

                st.markdown(
                    '<div class="panel-title">District-wise Evidence Summary</div>',
                    unsafe_allow_html=True
                )

                summary_rows = {}

                for r in evidence_records:

                    name = district_label(r.get("district_id"))

                    row = summary_rows.setdefault(name, {
                        "District": name, "Total": 0, "Pending": 0,
                        "Approved": 0, "Rejected": 0
                    })

                    row["Total"] += 1

                    status = r.get("evidence_status") or "SUBMITTED"

                    if status == "SUBMITTED":
                        row["Pending"] += 1
                    elif status == "APPROVED":
                        row["Approved"] += 1
                    elif status == "REJECTED":
                        row["Rejected"] += 1

                st.dataframe(
                    pd.DataFrame(list(summary_rows.values())),
                    hide_index=True,
                    width="stretch",
                    height=220
                )

            with st.container(border=True):

                st.markdown(
                    '<div class="panel-title">Evidence Submission Details</div>',
                    unsafe_allow_html=True
                )

                st.dataframe(
                    pd.DataFrame([
                        {
                            "Task": r.get("action_description"),
                            "Government Order": r.get("document_title"),
                            "District": district_label(r.get("district_id")),
                            "Uploaded By": r.get("uploaded_by"),
                            "Progress": str(r.get("new_status") or "").replace("_", " ").title(),
                            "Evidence Status": _evidence_label(r.get("evidence_status"))
                        }
                        for r in evidence_records
                    ]),
                    hide_index=True,
                    width="stretch",
                    height=300
                )
