"""Alerts page and the notification bell."""

from sqlalchemy import text
import streamlit as st

from database.connection import engine
from services.tracking import (
    _ensure_tracking_tables,
    _load_alerts,
    _show_tracking_setup_help,
    _tracking_setup_problem
)
from ui.components import alert_card, kpi


def render_notification_bell(user):
    """Bell with unread count at the top of the page."""

    try:

        _ensure_tracking_tables()

        with engine.connect() as conn:

            unread = conn.execute(
                text("""
                    SELECT COUNT(*)
                    FROM user_notifications
                    WHERE recipient_user_id = :u AND is_read = 0
                """),
                {"u": user["user_id"]}
            ).scalar_one()

            items = conn.execute(
                text("""
                    SELECT notification_id, category, message,
                           created_at, is_read
                    FROM user_notifications
                    WHERE recipient_user_id = :u
                    ORDER BY notification_id DESC
                    LIMIT 15
                """),
                {"u": user["user_id"]}
            ).mappings().all()

    except Exception:
        return

    icons = {
        "REMINDER": "⏰", "OVERDUE": "🔴", "ESCALATION": "🚨",
        "TASK": "📌", "EVIDENCE": "📎", "REVIEW": "✅"
    }

    _spacer, bell_column = st.columns([5, 1])

    with bell_column:

        with st.popover(f"🔔 {unread}" if unread else "🔔"):

            if not items:

                st.caption("No notifications yet.")

            for item in items:

                weight = "" if item["is_read"] else "**"

                st.markdown(
                    f"{icons.get(item['category'], '•')} "
                    f"{weight}{item['message']}{weight}"
                )

                st.caption(f"{item['created_at']:%d %b %Y, %H:%M}")

            if unread and st.button("Mark all as read", key="mark_all_read"):

                with engine.begin() as conn:
                    conn.execute(
                        text("""
                            UPDATE user_notifications
                            SET is_read = 1
                            WHERE recipient_user_id = :u
                        """),
                        {"u": user["user_id"]}
                    )

                st.rerun()


_ALERT_KINDS = {
    "ESCALATION": ("critical", "Escalation"),
    "OVERDUE": ("critical", "Overdue task"),
    "REMINDER": ("warning", "Deadline reminder"),
    "TASK": ("info", "New task"),
    "EVIDENCE": ("info", "Evidence submitted"),
    "REVIEW": ("info", "Evidence reviewed"),
}


def _alert_cards_html(alerts):

    cards = []

    for item in alerts:

        kind, title = _ALERT_KINDS.get(item["category"], ("info", "Notice"))

        when = item["created_at"]
        when_text = when.strftime("%d %b %Y, %H:%M") if hasattr(when, "strftime") else str(when)

        cards.append(alert_card(kind, title, item["message"], when_text))

    return "".join(cards)


def alerts_page(user):

    st.title("Alerts")

    st.caption("Reminders, overdue tasks and escalations sent to you")

    problem = _tracking_setup_problem()

    if problem:
        _show_tracking_setup_help(problem)
        return

    alerts = _load_alerts(user, 200)

    unread = sum(1 for a in alerts if not a["is_read"])

    critical = sum(
        1 for a in alerts if a["category"] in ("OVERDUE", "ESCALATION")
    )

    c1, c2, c3 = st.columns(3)

    kpi(c1, "Total Alerts", len(alerts), icon="🔔")
    kpi(c2, "Unread", unread, tone="orange", icon="📬")
    kpi(c3, "Overdue and Escalations", critical, tone="red", icon="🚨")

    st.markdown('<div style="height:.5rem"></div>', unsafe_allow_html=True)

    show_col, type_col, button_col = st.columns(
        [1, 1, 1], vertical_alignment="bottom"
    )

    show = show_col.selectbox(
        "Show", ["All", "Unread only"], key="alerts_show"
    )

    kinds = ["All types"] + [
        label for _kind, label in _ALERT_KINDS.values()
    ]

    chosen_kind = type_col.selectbox("Type", kinds, key="alerts_type")

    if button_col.button(
        "Mark all as read",
        key="alerts_mark_read",
        width="stretch"
    ):

        with engine.begin() as conn:
            conn.execute(
                text("""
                    UPDATE user_notifications
                    SET is_read = 1
                    WHERE recipient_user_id = :u
                """),
                {"u": user["user_id"]}
            )

        st.rerun()

    shown = [
        a for a in alerts
        if (show == "All" or not a["is_read"])
        and (
            chosen_kind == "All types"
            or _ALERT_KINDS.get(a["category"], ("", ""))[1] == chosen_kind
        )
    ]

    if not shown:

        st.info("No alerts to show.")

    else:

        st.markdown(_alert_cards_html(shown[:60]), unsafe_allow_html=True)

        if len(shown) > 60:
            st.caption(f"Showing the latest 60 of {len(shown)} alerts.")
