"""Creating tasks and district assignments from an approved extraction."""

from datetime import datetime
import re

from sqlalchemy import text

from database.connection import engine
from modules.authorization import require_role
from modules.task_management import (
    _match_district_ids,
    create_tasks_from_approved_extraction,
    get_approved_extraction_for_task_creation
)
from services.tracking import _short, log_audit, notify


def _resolve_district_ids(reviewed_content):

    with engine.connect() as conn:
        district_rows = conn.execute(
            text("""
                SELECT district_id, district_name
                FROM districts
                ORDER BY district_id
            """)
        ).mappings().all()

    return _match_district_ids(
        reviewed_content.get("district_applicability"),
        [dict(row) for row in district_rows]
    )


def get_approved_extractions_without_tasks(user):

    require_role(user, ["State Administrator"])

    query = text("""
        SELECT
            ed.extraction_id,
            d.title AS document_title,
            d.order_number
        FROM extracted_data ed
        JOIN documents d
            ON ed.document_id = d.document_id
        WHERE ed.review_status = 'APPROVED'
          AND NOT EXISTS (
              SELECT 1
              FROM tasks t
              WHERE t.extraction_id = ed.extraction_id
          )
          AND NOT EXISTS (
              SELECT 1
              FROM tasks t2
              WHERE t2.document_id = ed.document_id
          )
        ORDER BY ed.extraction_id DESC
    """)

    with engine.connect() as conn:
        rows = conn.execute(query).mappings().all()

    return [dict(row) for row in rows]


def _create_assignments_for_districts(user, extraction_id, district_ids):

    with engine.begin() as conn:

        tasks = conn.execute(
            text("""
                SELECT t.task_id, t.due_date, d.department_id
                FROM tasks t
                JOIN documents d ON t.document_id = d.document_id
                WHERE t.extraction_id = :extraction_id
            """),
            {"extraction_id": extraction_id}
        ).mappings().all()

        if not tasks:
            raise ValueError("No tasks found for this extraction.")

        for task in tasks:

            for district_id in district_ids:

                officer = conn.execute(
                    text("""
                        SELECT user_id
                        FROM users
                        WHERE district_id = :district_id
                          AND department_id = :department_id
                          AND role_id = (
                              SELECT role_id
                              FROM roles
                              WHERE role_name = 'District Department Officer'
                          )
                          AND is_active = 1
                        ORDER BY user_id
                        LIMIT 1
                    """),
                    {
                        "district_id": district_id,
                        "department_id": task["department_id"]
                    }
                ).mappings().first()

                conn.execute(
                    text("""
                        INSERT INTO task_assignments (
                            task_id,
                            district_id,
                            department_id,
                            assigned_user_id,
                            assigned_by,
                            status,
                            due_date
                        )
                        VALUES (
                            :task_id,
                            :district_id,
                            :department_id,
                            :assigned_user_id,
                            :assigned_by,
                            :status,
                            :due_date
                        )
                    """),
                    {
                        "task_id": task["task_id"],
                        "district_id": district_id,
                        "department_id": task["department_id"],
                        "assigned_user_id": (
                            officer["user_id"] if officer else None
                        ),
                        "assigned_by": user["user_id"],
                        "status": "PENDING" if officer else "UNASSIGNED",
                        "due_date": task["due_date"]
                    }
                )


def generate_tasks_and_assignments(user, extraction_id):
    """Create tasks and district assignments for an approved extraction.
    Safe to run again if an earlier attempt stopped half-way.
    Returns (number_of_tasks, number_of_assignments)."""

    require_role(user, ["State Administrator"])

    extraction = get_approved_extraction_for_task_creation(
        user,
        extraction_id
    )

    # Check the districts first, so no tasks are created if this fails
    district_ids = _resolve_district_ids(extraction["reviewed_content"])

    count_tasks = "SELECT COUNT(*) FROM tasks WHERE extraction_id = :e"

    count_assignments = """
        SELECT COUNT(*)
        FROM task_assignments ta
        JOIN tasks t ON ta.task_id = t.task_id
        WHERE t.extraction_id = :e
    """

    with engine.connect() as conn:
        task_count = conn.execute(
            text(count_tasks), {"e": extraction_id}
        ).scalar_one()

    if task_count == 0:
        create_tasks_from_approved_extraction(user, extraction_id)

    with engine.connect() as conn:
        assignment_count = conn.execute(
            text(count_assignments), {"e": extraction_id}
        ).scalar_one()

    if assignment_count == 0:
        _create_assignments_for_districts(user, extraction_id, district_ids)

        try:
            with engine.connect() as conn:
                auto_assigned = conn.execute(
                    text("""
                        SELECT ta.assignment_id, ta.assigned_user_id,
                               t.action_description
                        FROM task_assignments ta
                        JOIN tasks t ON ta.task_id = t.task_id
                        WHERE t.extraction_id = :e
                          AND ta.assigned_user_id IS NOT NULL
                    """),
                    {"e": extraction_id}
                ).mappings().all()

            for item in auto_assigned:
                notify(
                    [item["assigned_user_id"]], "TASK",
                    "New task assigned: "
                    f"\"{_short(item['action_description'])}\"",
                    item["assignment_id"]
                )
        except Exception:
            pass

    with engine.connect() as conn:
        final_tasks = conn.execute(
            text(count_tasks), {"e": extraction_id}
        ).scalar_one()
        final_assignments = conn.execute(
            text(count_assignments), {"e": extraction_id}
        ).scalar_one()

    log_audit(
        user, "TASKS_CREATED", "extraction", extraction_id,
        f"{final_tasks} task(s), {final_assignments} assignment(s)"
    )

    return final_tasks, final_assignments


def _clean_deadlines(lines):
    """Find the real dates inside deadline text, even when they have labels.

    Example: "Final report submission by DEO, Puri: 10 December 2026"
    becomes "10 December 2026". Dates are returned latest first, because
    task creation uses the first date in the list (the final deadline).
    """

    month_names = (
        "january|february|march|april|may|june|july|august|"
        "september|october|november|december|"
        "jan|feb|mar|apr|jun|jul|aug|sept|sep|oct|nov|dec"
    )

    day_month_year = re.compile(
        r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(" + month_names + r")\.?,?\s+(\d{4})\b",
        re.IGNORECASE
    )

    month_day_year = re.compile(
        r"\b(" + month_names + r")\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})\b",
        re.IGNORECASE
    )

    iso_date = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")

    slash_date = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")

    month_numbers = {
        name: number for number, name in enumerate(
            ["jan", "feb", "mar", "apr", "may", "jun",
             "jul", "aug", "sep", "oct", "nov", "dec"], start=1
        )
    }

    found = set()

    def add(year, month, day):
        try:
            found.add(datetime(int(year), int(month), int(day)).date())
        except ValueError:
            pass  # not a real date, such as 31 February

    if isinstance(lines, str):
        lines = [lines]

    for line in lines or []:

        text_line = str(line)

        for day, month, year in day_month_year.findall(text_line):
            add(year, month_numbers[month[:3].lower()], day)

        for month, day, year in month_day_year.findall(text_line):
            add(year, month_numbers[month[:3].lower()], day)

        for year, month, day in iso_date.findall(text_line):
            add(year, month, day)

        for day, month, year in slash_date.findall(text_line):
            add(year, month, day)

    return [
        d.strftime("%d %B %Y")
        for d in sorted(found, reverse=True)
    ]
