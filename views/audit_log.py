"""Audit Log page."""

import pandas as pd
from sqlalchemy import text
import streamlit as st

from database.connection import engine
from modules.authorization import require_role
from services.tracking import (
    _ensure_tracking_tables,
    _show_tracking_setup_help
)


def audit_log_page(user):

    require_role(user, ["State Administrator"])

    st.title("Audit Log")

    st.caption("A record of important actions in the system")

    try:

        _ensure_tracking_tables()

        with engine.connect() as conn:
            rows = conn.execute(text("""
                SELECT event_id, created_at, actor_name, actor_role,
                       action, record_type, record_id, details
                FROM audit_events
                ORDER BY event_id DESC
                LIMIT 1000
            """)).mappings().all()

    except Exception as error:

        _show_tracking_setup_help(str(error))
        return

    if not rows:

        st.info("No activity has been recorded yet.")
        return

    log_df = pd.DataFrame([dict(row) for row in rows])

    search_col, action_col = st.columns([2, 1])

    search_text = search_col.text_input(
        "Search",
        placeholder="Search by user or details...",
        key="audit_search"
    ).strip().lower()

    actions = sorted(log_df["action"].dropna().unique().tolist())

    chosen_action = action_col.selectbox(
        "Action",
        ["All Actions"] + actions,
        format_func=lambda a: a.replace("_", " ").title(),
        key="audit_action"
    )

    if search_text:
        log_df = log_df[
            log_df["actor_name"].fillna("").str.lower().str.contains(search_text)
            | log_df["details"].fillna("").str.lower().str.contains(search_text)
        ]

    if chosen_action != "All Actions":
        log_df = log_df[log_df["action"] == chosen_action]

    display_df = pd.DataFrame({
        "When": pd.to_datetime(log_df["created_at"]).dt.strftime("%d %b %Y, %H:%M"),
        "User": log_df["actor_name"].fillna("-"),
        "Role": log_df["actor_role"].fillna("-"),
        "Action": log_df["action"].str.replace("_", " ").str.title(),
        "Record": [
            f"{t} #{i}" if t and pd.notna(i) else "-"
            for t, i in zip(log_df["record_type"], log_df["record_id"])
        ],
        "Details": log_df["details"].fillna("-")
    })

    st.caption(f"Showing {len(display_df)} of the latest 1000 events")

    st.dataframe(display_df, hide_index=True, width="stretch")

    st.download_button(
        "Export log (CSV)",
        data=display_df.to_csv(index=False).encode("utf-8"),
        file_name="audit_log.csv",
        mime="text/csv"
    )
