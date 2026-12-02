"""Audit log, notifications, deadline reminders and escalation."""

from datetime import datetime

import pandas as pd
from sqlalchemy import text
import streamlit as st

from database.connection import engine


#
# Rules (change the two numbers below to change the behaviour):
#   - Reminder: a task not yet completed gets a reminder this many
#     days before its due date.
#   - Overdue: when the due date has passed, the officer and the
#     District Administrator are told.
#   - Escalation: when a task is overdue by this many days, the State
#     Administrator and the Department Officer are also told.
REMINDER_DAYS_BEFORE_DUE = 3

ESCALATE_TO_STATE_AFTER_DAYS = 7

_AUDIT_TABLE_SQL = """CREATE TABLE IF NOT EXISTS audit_events (
    event_id INT AUTO_INCREMENT PRIMARY KEY,
    actor_user_id INT NULL,
    actor_name VARCHAR(150) NULL,
    actor_role VARCHAR(80) NULL,
    action VARCHAR(80) NOT NULL,
    record_type VARCHAR(60) NULL,
    record_id INT NULL,
    details VARCHAR(500) NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_audit_created (created_at)
)"""

_NOTIFICATION_TABLE_SQL = """CREATE TABLE IF NOT EXISTS user_notifications (
    notification_id INT AUTO_INCREMENT PRIMARY KEY,
    recipient_user_id INT NOT NULL,
    category VARCHAR(40) NOT NULL,
    message VARCHAR(500) NOT NULL,
    assignment_id INT NULL,
    dedupe_key VARCHAR(120) NULL,
    is_read TINYINT(1) NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_notification_dedupe (recipient_user_id, dedupe_key),
    INDEX idx_notification_user (recipient_user_id, is_read)
)"""

TRACKING_SETUP_SQL = _AUDIT_TABLE_SQL + ";\n\n" + _NOTIFICATION_TABLE_SQL + ";"


@st.cache_resource(show_spinner=False)
def _ensure_tracking_tables():
    """Make sure the audit and notification tables exist.

    Tables that already exist are left alone, so the database user does
    not need permission to create tables once they have been created."""

    from sqlalchemy import inspect as sa_inspect

    existing = set(sa_inspect(engine).get_table_names())

    with engine.begin() as conn:

        if "audit_events" not in existing:
            conn.execute(text(_AUDIT_TABLE_SQL))

        if "user_notifications" not in existing:
            conn.execute(text(_NOTIFICATION_TABLE_SQL))

    return True


def _show_tracking_setup_help(error_text):
    """Explain a missing-table problem and show the commands to fix it."""

    if "denied" in error_text.lower():
        st.error(
            "The database user used by this app is not allowed to create "
            "the two tables that store the audit log and alerts."
        )
    else:
        st.error(f"The audit and alert tables could not be set up: {error_text}")

    st.markdown(
        "Ask whoever manages the database (or open MySQL as an administrator, "
        "such as the `root` user) to run these commands once. Then refresh "
        "this page."
    )

    st.code(TRACKING_SETUP_SQL, language="sql")


def _tracking_setup_problem():
    """Return None when the tables are ready, otherwise the error text."""

    try:
        _ensure_tracking_tables()
        return None
    except Exception as error:
        return str(error)


def log_audit(user, action, record_type=None, record_id=None, details=None):
    """Record an important action. Never stops the real work if it fails."""

    try:

        _ensure_tracking_tables()

        with engine.begin() as conn:
            conn.execute(
                text("""
                    INSERT INTO audit_events (
                        actor_user_id, actor_name, actor_role,
                        action, record_type, record_id, details
                    )
                    VALUES (
                        :uid, :name, :role,
                        :action, :rtype, :rid, :details
                    )
                """),
                {
                    "uid": user.get("user_id") if user else None,
                    "name": user.get("full_name") if user else None,
                    "role": user.get("role_name") if user else None,
                    "action": action,
                    "rtype": record_type,
                    "rid": record_id,
                    "details": (str(details)[:500] if details else None)
                }
            )

    except Exception:
        pass


def notify(recipient_ids, category, message, assignment_id=None, dedupe_key=None):
    """Send an in-app notification. A dedupe key stops repeats."""

    try:

        _ensure_tracking_tables()

        with engine.begin() as conn:
            for recipient_id in set(r for r in recipient_ids if r):
                conn.execute(
                    text("""
                        INSERT IGNORE INTO user_notifications (
                            recipient_user_id, category, message,
                            assignment_id, dedupe_key
                        )
                        VALUES (:r, :c, :m, :a, :d)
                    """),
                    {
                        "r": recipient_id,
                        "c": category,
                        "m": str(message)[:500],
                        "a": assignment_id,
                        "d": dedupe_key
                    }
                )

    except Exception:
        pass


def _short(value, limit=80):

    value = str(value or "").strip()

    return value if len(value) <= limit else value[:limit - 3] + "..."


def _users_with_role(role_name, district_id=None, department_id=None):
    """User ids of active users with a role (optionally in a district/department)."""

    sql = """
        SELECT u.user_id
        FROM users u
        JOIN roles r ON u.role_id = r.role_id
        WHERE r.role_name = :role
          AND u.is_active = 1
    """

    params = {"role": role_name}

    if district_id is not None:
        sql += " AND u.district_id = :district_id"
        params["district_id"] = district_id

    if department_id is not None:
        sql += " AND u.department_id = :department_id"
        params["department_id"] = department_id

    try:
        with engine.connect() as conn:
            return [row[0] for row in conn.execute(text(sql), params)]
    except Exception:
        return []


def _assigned_officer_id(assignment_id):

    try:
        with engine.connect() as conn:
            return conn.execute(
                text("""
                    SELECT assigned_user_id
                    FROM task_assignments
                    WHERE assignment_id = :a
                """),
                {"a": assignment_id}
            ).scalar_one_or_none()
    except Exception:
        return None


@st.cache_data(ttl=600, show_spinner=False)
def run_deadline_checks():
    """Create reminders, overdue alerts and escalations.

    Safe to run often: each alert is created only once. Runs at most
    once every 10 minutes."""

    try:

        _ensure_tracking_tables()

        with engine.connect() as conn:
            rows = conn.execute(text("""
                SELECT
                    ta.assignment_id,
                    ta.due_date,
                    ta.assigned_user_id,
                    ta.district_id,
                    ta.department_id,
                    t.action_description,
                    d.district_name,
                    u.full_name AS officer
                FROM task_assignments ta
                JOIN tasks t ON ta.task_id = t.task_id
                JOIN districts d ON ta.district_id = d.district_id
                LEFT JOIN users u ON ta.assigned_user_id = u.user_id
                WHERE ta.due_date IS NOT NULL
                  AND ta.status <> 'COMPLETED'
            """)).mappings().all()

    except Exception:
        return 0

    today = datetime.now().date()

    district_admins = {}

    handled = 0

    for row in rows:

        due = pd.to_datetime(row["due_date"], errors="coerce")

        if pd.isna(due):
            continue

        due_date = due.date()

        days_left = (due_date - today).days

        task_text = _short(row["action_description"])

        assignment_id = row["assignment_id"]

        officer_id = row["assigned_user_id"]

        district = row["district_name"]

        if row["district_id"] not in district_admins:
            district_admins[row["district_id"]] = _users_with_role(
                "District Administrator",
                district_id=row["district_id"]
            )

        admins = district_admins[row["district_id"]]

        if 0 <= days_left <= REMINDER_DAYS_BEFORE_DUE:

            when = "today" if days_left == 0 else f"in {days_left} day(s)"

            note = "" if officer_id else " No officer has been assigned yet."

            notify(
                [officer_id] if officer_id else admins,
                "REMINDER",
                f"Reminder: \"{task_text}\" ({district}) is due {when}, "
                f"on {due_date:%d %b %Y}.{note}",
                assignment_id,
                f"reminder:{assignment_id}:{due_date}"
            )

            handled += 1

        elif days_left < 0:

            days_late = -days_left

            notify(
                [officer_id] + admins,
                "OVERDUE",
                f"Overdue: \"{task_text}\" ({district}) was due on "
                f"{due_date:%d %b %Y}. Assigned to: "
                f"{row['officer'] or 'no officer'}.",
                assignment_id,
                f"overdue:{assignment_id}:{due_date}"
            )

            handled += 1

            if days_late >= ESCALATE_TO_STATE_AFTER_DAYS:

                notify(
                    _users_with_role("State Administrator")
                    + _users_with_role(
                        "Department Officer",
                        department_id=row["department_id"]
                    ),
                    "ESCALATION",
                    f"Escalation: \"{task_text}\" ({district}) is "
                    f"{days_late} days overdue.",
                    assignment_id,
                    f"escalate:{assignment_id}:{due_date}"
                )

    return handled


def _unread_count(user_id):

    try:
        _ensure_tracking_tables()
        with engine.connect() as conn:
            return conn.execute(
                text("""
                    SELECT COUNT(*)
                    FROM user_notifications
                    WHERE recipient_user_id = :u AND is_read = 0
                """),
                {"u": user_id}
            ).scalar_one()
    except Exception:
        return 0


def _load_alerts(user, limit):

    try:
        _ensure_tracking_tables()
        with engine.connect() as conn:
            rows = conn.execute(
                text("""
                    SELECT notification_id, category, message,
                           created_at, is_read
                    FROM user_notifications
                    WHERE recipient_user_id = :u
                    ORDER BY notification_id DESC
                    LIMIT :n
                """),
                {"u": user["user_id"], "n": limit}
            ).mappings().all()
        return [dict(row) for row in rows]
    except Exception:
        return []
