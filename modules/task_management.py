import json
import re

from sqlalchemy import text

from database.connection import engine
from modules.authorization import require_role
from datetime import datetime
import uuid
from pathlib import Path

# =====================================================
# TASK EVIDENCE STORAGE LOCATION
# =====================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

EVIDENCE_STORAGE = PROJECT_ROOT / "storage" / "evidence"

def get_approved_extraction_for_task_creation(user, extraction_id):

    # Only State Administrator can create official tasks
    require_role(user, ["State Administrator"])

    query = text("""
        SELECT
            ed.extraction_id,
            ed.document_id,
            ed.review_status,
            ed.reviewed_content,
            d.department_id,
            d.title AS document_title
        FROM extracted_data ed
        JOIN documents d
            ON ed.document_id = d.document_id
        WHERE ed.extraction_id = :extraction_id
    """)

    with engine.connect() as conn:

        result = conn.execute(
            query,
            {"extraction_id": extraction_id}
        ).mappings().first()

    if not result:
        raise ValueError("Extraction record not found.")

    if result["review_status"] != "APPROVED":
        raise ValueError(
            "Only approved extractions can generate official tasks."
        )

    reviewed_content = result["reviewed_content"]

    if not reviewed_content:
        raise ValueError("Reviewed extraction content not found.")

    if isinstance(reviewed_content, str):
        reviewed_content = json.loads(reviewed_content)

    if not isinstance(reviewed_content, dict):
        raise ValueError("Reviewed extraction must be a dictionary.")

    return {
        "extraction_id": result["extraction_id"],
        "document_id": result["document_id"],
        "department_id": result["department_id"],
        "document_title": result["document_title"],
        "reviewed_content": reviewed_content
    }
def parse_task_due_date(deadline):

    if not deadline:
        return None

    if isinstance(deadline, list):
        deadline = next(
            (item for item in deadline if item),
            None
        )

    if not deadline:
        return None

    # Remove ordinal suffixes: "15th March 2027" -> "15 March 2027"
    cleaned = re.sub(
        r"\b(\d{1,2})(?:st|nd|rd|th)\b",
        r"\1",
        str(deadline).strip(),
        flags=re.IGNORECASE
    )

    # "Sept" is not understood by strptime
    cleaned = re.sub(r"\bSept\b", "Sep", cleaned, flags=re.IGNORECASE)

    # Tidy up commas and extra spaces: "March 15,  2027" -> "March 15 2027"
    cleaned = re.sub(r"\s+", " ", cleaned.replace(",", " ")).strip()

    supported_formats = [
        "%d %B %Y",
        "%d %b %Y",
        "%B %d %Y",
        "%b %d %Y",
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%d-%m-%Y",
        "%d.%m.%Y"
    ]

    for date_format in supported_formats:
        try:
            return datetime.strptime(cleaned, date_format).date()

        except ValueError:
            continue

    raise ValueError(
        f"Unsupported deadline format: {deadline}"
    )
def create_tasks_from_approved_extraction(user, extraction_id):

    # Only State Administrator can create official tasks
    require_role(user, ["State Administrator"])

    # Get approved and reviewed information
    extraction = get_approved_extraction_for_task_creation(
        user,
        extraction_id
    )

    reviewed_content = extraction["reviewed_content"]

    required_actions = reviewed_content.get("required_actions", [])

    if not isinstance(required_actions, list) or not required_actions:
        raise ValueError("No valid required actions found.")

    # Convert deadline into Python date
    due_date = parse_task_due_date(
        reviewed_content.get("deadline")
    )

    created_tasks = []

    # Insert all tasks in one database transaction
    with engine.begin() as conn:

        # Prevent accidental duplicate task creation
        existing_count = conn.execute(
            text("""
                SELECT COUNT(*)
                FROM tasks
                WHERE extraction_id = :extraction_id
            """),
            {"extraction_id": extraction_id}
        ).scalar_one()

        if existing_count > 0:
            raise ValueError(
                "Tasks have already been created for this extraction."
            )

        for action in required_actions:

            if not isinstance(action, str) or not action.strip():
                continue
             # Apply deadline only to the report submission task
            action_due_date = (
                due_date
                if "submit" in action.lower()
                and "retain" not in action.lower()
                else None
            )

            result = conn.execute(
                text("""
                    INSERT INTO tasks (
                        document_id,
                        extraction_id,
                        action_description,
                        due_date,
                        created_by
                    )
                    VALUES (
                        :document_id,
                        :extraction_id,
                        :action_description,
                        :due_date,
                        :created_by
                    )
                """),
                {
                    "document_id": extraction["document_id"],
                    "extraction_id": extraction_id,
                    "action_description": action.strip(),
                    "due_date": action_due_date,
                    "created_by": user["user_id"]
                }
            )

            created_tasks.append(result.lastrowid)

    return created_tasks

def _match_district_ids(value, district_rows):
    """Work out which districts an order applies to.

    value: the reviewed 'district_applicability' (text or list).
    district_rows: [{'district_id': .., 'district_name': ..}, ...]
    Returns a list of district ids.

    Examples:
      "ALL_DISTRICTS"                     -> every district
      "Puri"                              -> Puri
      "Puri only. Does not apply to any other district." -> Puri
      "All districts except Puri"         -> every district except Puri
    """
    if value is None or (isinstance(value, (str, list)) and not value):
        raise ValueError(
            "District applicability is missing. In the review form, enter "
            "ALL_DISTRICTS or the district names separated by commas."
        )

    if isinstance(value, list):
        applicability_text = " ".join(str(item) for item in value)
    else:
        applicability_text = str(value)

    lowered = applicability_text.lower()

    # Split the text at the first exclusion phrase. Districts named before
    # it are included; districts named after it are excluded.
    exclusion = re.search(
        r"\b(does not|do not|not apply|not applicable|shall not|"
        r"except|excluding|other than|not for)\b",
        lowered
    )

    if exclusion:
        included_text = lowered[:exclusion.start()]
        excluded_text = lowered[exclusion.end():]
    else:
        included_text = lowered
        excluded_text = ""

    def names_in(text_part):
        found = []
        for row in district_rows:
            name = str(row["district_name"]).strip().lower()
            if name and re.search(r"\b" + re.escape(name) + r"\b", text_part):
                found.append(row["district_id"])
        return found

    all_districts = "all_districts" in included_text.replace(" ", "_")

    if all_districts:
        matched = [row["district_id"] for row in district_rows]
    else:
        matched = names_in(included_text)

    excluded_ids = set(names_in(excluded_text))

    matched = [d for d in matched if d not in excluded_ids]

    if not matched:
        raise ValueError(
            f"No district name could be recognised in '{applicability_text}'. "
            "Use ALL_DISTRICTS or exact district names such as Puri."
        )

    return matched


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
        ORDER BY ed.extraction_id DESC
    """)

    with engine.connect() as conn:
        rows = conn.execute(query).mappings().all()

    return [dict(row) for row in rows]


def generate_tasks_and_assignments(user, extraction_id):
    """Create tasks and district assignments for an approved extraction.

    Safe to run again if an earlier attempt stopped half-way.
    Returns (number_of_tasks, number_of_assignments).
    """
    require_role(user, ["State Administrator"])

    extraction = get_approved_extraction_for_task_creation(
        user,
        extraction_id
    )

    # Check the districts first, so no tasks are created if this fails
    _resolve_district_ids(extraction["reviewed_content"])

    with engine.connect() as conn:

        task_count = conn.execute(
            text("SELECT COUNT(*) FROM tasks WHERE extraction_id = :e"),
            {"e": extraction_id}
        ).scalar_one()

        assignment_count = conn.execute(
            text("""
                SELECT COUNT(*)
                FROM task_assignments ta
                JOIN tasks t ON ta.task_id = t.task_id
                WHERE t.extraction_id = :e
            """),
            {"e": extraction_id}
        ).scalar_one()

    if task_count == 0:
        create_tasks_from_approved_extraction(user, extraction_id)

    if assignment_count == 0:
        create_district_assignments(user, extraction_id)

    with engine.connect() as conn:

        final_tasks = conn.execute(
            text("SELECT COUNT(*) FROM tasks WHERE extraction_id = :e"),
            {"e": extraction_id}
        ).scalar_one()

        final_assignments = conn.execute(
            text("""
                SELECT COUNT(*)
                FROM task_assignments ta
                JOIN tasks t ON ta.task_id = t.task_id
                WHERE t.extraction_id = :e
            """),
            {"e": extraction_id}
        ).scalar_one()

    return final_tasks, final_assignments


def create_district_assignments(user, extraction_id):

    require_role(user, ["State Administrator"])

    # Verify that the extraction is approved
    extraction = get_approved_extraction_for_task_creation(
        user,
        extraction_id
    )

    reviewed_content = extraction["reviewed_content"]

    district_ids = _resolve_district_ids(reviewed_content)

    created_assignments = []

    with engine.begin() as conn:

        # Get all tasks belonging to this extraction
        tasks = conn.execute(
            text("""
                SELECT
                    t.task_id,
                    t.due_date,
                    d.department_id
                FROM tasks t
                JOIN documents d
                    ON t.document_id = d.document_id
                WHERE t.extraction_id = :extraction_id
            """),
            {"extraction_id": extraction_id}
        ).mappings().all()

        if not tasks:
            raise ValueError("No tasks found for this extraction.")
                # Prevent duplicate district assignments
        existing_count = conn.execute(
            text("""
                SELECT COUNT(*)
                FROM task_assignments ta
                JOIN tasks t
                    ON ta.task_id = t.task_id
                WHERE t.extraction_id = :extraction_id
            """),
            {"extraction_id": extraction_id}
        ).scalar_one()

        if existing_count > 0:
            raise ValueError(
                "District assignments already exist for this extraction."
            )

        # Districts this order applies to
        districts = [
            {"district_id": district_id}
            for district_id in district_ids
        ]

        for task in tasks:

            for district in districts:

                # Find an active District Department Officer
                officer = conn.execute(
                    text("""
                        SELECT user_id
                        FROM users
                        WHERE district_id = :district_id
                          AND department_id = :department_id
                          AND role_id = (SELECT role_id FROM roles WHERE role_name = 'District Department Officer')
                          AND is_active = 1
                        ORDER BY user_id
                        LIMIT 1
                    """),
                    {
                        "district_id": district["district_id"],
                        "department_id": task["department_id"]
                    }
                ).mappings().first()

                assigned_user_id = (
                    officer["user_id"] if officer else None
                )

                assignment_status = (
                    "PENDING" if officer else "UNASSIGNED"
                )

                # Insert district-level assignment
                result = conn.execute(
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
                        "district_id": district["district_id"],
                        "department_id": task["department_id"],
                        "assigned_user_id": assigned_user_id,
                        "assigned_by": user["user_id"],
                        "status": assignment_status,
                        "due_date": task["due_date"]
                    }
                )

                created_assignments.append(result.lastrowid)

    return created_assignments

def get_officer_assignments(user):

    # Only District Department Officers can access this function
    require_role(user, ["District Department Officer"])

    # Validate the officer's district and department
    if not user.get("district_id") or not user.get("department_id"):
        raise ValueError(
            "Officer district or department information is missing."
        )

    query = text("""
        SELECT
            ta.assignment_id,
            ta.task_id,
            ta.status AS assignment_status,
            ta.due_date,
            t.action_description,
            t.priority,
            d.title AS document_title,
            d.order_number
        FROM task_assignments ta
        JOIN tasks t
            ON ta.task_id = t.task_id
        JOIN documents d
            ON t.document_id = d.document_id
        WHERE ta.assigned_user_id = :user_id
          AND ta.district_id = :district_id
          AND ta.department_id = :department_id
        ORDER BY ta.due_date IS NULL, ta.due_date
    """)

    with engine.connect() as conn:

        assignments = conn.execute(
            query,
            {
                "user_id": user["user_id"],
                "district_id": user["district_id"],
                "department_id": user["department_id"]
            }
        ).mappings().all()

    return [dict(row) for row in assignments]

def is_assignment_locked(conn, assignment_id):
    """A task is locked once it is COMPLETED and its latest evidence
    has been APPROVED by the District Administrator."""

    row = conn.execute(
        text("""
            SELECT ta.status, tu.evidence_status
            FROM task_assignments ta
            LEFT JOIN task_updates tu
                ON tu.assignment_id = ta.assignment_id
               AND tu.update_id = (
                   SELECT MAX(update_id)
                   FROM task_updates
                   WHERE assignment_id = ta.assignment_id
                     AND evidence_path IS NOT NULL
               )
            WHERE ta.assignment_id = :assignment_id
        """),
        {"assignment_id": assignment_id}
    ).mappings().first()

    return bool(
        row
        and row["status"] == "COMPLETED"
        and row["evidence_status"] == "APPROVED"
    )


def _has_usable_evidence(conn, assignment_id):
    """True if the latest evidence for this task exists and was not rejected."""

    row = conn.execute(
        text("""
            SELECT evidence_status
            FROM task_updates
            WHERE assignment_id = :assignment_id
              AND evidence_path IS NOT NULL
            ORDER BY update_id DESC
            LIMIT 1
        """),
        {"assignment_id": assignment_id}
    ).mappings().first()

    return bool(row and row["evidence_status"] != "REJECTED")


def update_assignment_progress(
    user,
    assignment_id,
    new_status,
    remarks=None,
    evidence_path=None
):

    # Only District Department Officers can update assignments
    require_role(user, ["District Department Officer"])

    # Validate requested status
    allowed_statuses = [
        "PENDING",
        "IN_PROGRESS",
        "COMPLETED"
    ]

    if new_status not in allowed_statuses:
        raise ValueError("Invalid task status.")

    if not remarks or not remarks.strip():
        raise ValueError("Please provide progress remarks.")

    clean_remarks = remarks.strip()

    with engine.begin() as conn:

        # Verify assignment ownership
        assignment = conn.execute(
            text("""
                SELECT assignment_id, status
                FROM task_assignments
                WHERE assignment_id = :assignment_id
                  AND assigned_user_id = :user_id
                  AND district_id = :district_id
                  AND department_id = :department_id
                FOR UPDATE
            """),
            {
                "assignment_id": assignment_id,
                "user_id": user["user_id"],
                "district_id": user["district_id"],
                "department_id": user["department_id"]
            }
        ).mappings().first()

        if not assignment:
            raise ValueError(
                "Assignment not found or not assigned to you."
            )

        old_status = assignment["status"]

        # A completed task with approved evidence cannot be changed
        if is_assignment_locked(conn, assignment_id):
            raise ValueError(
                "This task is completed and its evidence has been "
                "approved. It is locked and cannot be changed."
            )

        # A task can only be completed with evidence attached
        if (
            new_status == "COMPLETED"
            and not evidence_path
            and not _has_usable_evidence(conn, assignment_id)
        ):
            raise ValueError(
                "Please attach evidence before marking this task as "
                "Completed."
            )

        # Check the latest progress history
        latest_update = conn.execute(
            text("""
                SELECT new_status, remarks, evidence_path
                FROM task_updates
                WHERE assignment_id = :assignment_id
                ORDER BY update_id DESC
                LIMIT 1
            """),
            {
                "assignment_id": assignment_id
            }
        ).mappings().first()

        # Prevent identical submissions
        if latest_update:
            if (
                latest_update["new_status"] == new_status
                and latest_update["remarks"] == clean_remarks
                and latest_update["evidence_path"] == evidence_path
            ):
                return (
                    "No changes detected. "
                    "This progress update has already been submitted."
                )

        # Update assignment status
        conn.execute(
            text("""
                UPDATE task_assignments
                SET status = :new_status
                WHERE assignment_id = :assignment_id
            """),
            {
                "new_status": new_status,
                "assignment_id": assignment_id
            }
        )

        # Insert progress history and evidence path
        conn.execute(
            text("""
                INSERT INTO task_updates (
                    assignment_id,
                    updated_by,
                    old_status,
                    new_status,
                    remarks,
                    evidence_path
                )
                VALUES (
                    :assignment_id,
                    :updated_by,
                    :old_status,
                    :new_status,
                    :remarks,
                    :evidence_path
                )
            """),
            {
                "assignment_id": assignment_id,
                "updated_by": user["user_id"],
                "old_status": old_status,
                "new_status": new_status,
                "remarks": clean_remarks,
                "evidence_path": evidence_path
            }
        )

    return "Task progress updated successfully."


def upload_task_evidence(user, assignment_id, uploaded_file):

    # Only District Department Officers can upload evidence
    require_role(user, ["District Department Officer"])

    # Validate uploaded file
    if not uploaded_file:
        raise ValueError("Please select an evidence file.")

    # Validate file extension
    original_filename = Path(uploaded_file.name).name
    file_extension = Path(original_filename).suffix.lower()

    allowed_extensions = [
        ".pdf",
        ".docx",
        ".jpg",
        ".jpeg",
        ".png"
    ]

    if file_extension not in allowed_extensions:
        raise ValueError(
            "Only PDF, DOCX, JPG, JPEG and PNG files are allowed."
        )

    # Read uploaded file
    file_data = uploaded_file.getvalue()

    if not file_data:
        raise ValueError("The selected file is empty.")

    # Maximum file size: 20 MB
    if len(file_data) > 20 * 1024 * 1024:
        raise ValueError("Evidence file must not exceed 20 MB.")

    # Verify assignment ownership
    with engine.connect() as conn:

        assignment = conn.execute(
            text("""
                SELECT assignment_id
                FROM task_assignments
                WHERE assignment_id = :assignment_id
                  AND assigned_user_id = :user_id
                  AND district_id = :district_id
                  AND department_id = :department_id
            """),
            {
                "assignment_id": assignment_id,
                "user_id": user["user_id"],
                "district_id": user["district_id"],
                "department_id": user["department_id"]
            }
        ).first()

    if not assignment:
        raise ValueError(
            "Assignment not found or not assigned to you."
        )

    with engine.connect() as conn:
        if is_assignment_locked(conn, assignment_id):
            raise ValueError(
                "This task is completed and its evidence has been "
                "approved. It is locked and cannot be changed."
            )

    # Generate a unique filename
    unique_filename = (
        f"{uuid.uuid4().hex}{file_extension}"
    )

    # Create evidence storage folder
    EVIDENCE_STORAGE.mkdir(
        parents=True,
        exist_ok=True
    )

    file_path = EVIDENCE_STORAGE / unique_filename

    # Save evidence file
    file_path.write_bytes(file_data)

    # Return relative path for database storage
    return str(
        Path("storage") / "evidence" / unique_filename
    )

def resubmit_task_evidence(user, assignment_id, uploaded_file, remarks):

    require_role(user, ["District Department Officer"])

    if not remarks or not remarks.strip():
        raise ValueError("Please provide resubmission remarks.")

    clean_remarks = remarks.strip()

    # Verify the assignment and latest evidence review
    with engine.connect() as conn:

        latest = conn.execute(
            text("""
                SELECT
                    tu.update_id,
                    tu.new_status,
                    tu.evidence_status,
                    ta.status

                FROM task_updates tu

                JOIN task_assignments ta
                    ON tu.assignment_id = ta.assignment_id

                WHERE tu.assignment_id = :assignment_id
                  AND ta.assigned_user_id = :user_id
                  AND ta.district_id = :district_id
                  AND ta.department_id = :department_id

                ORDER BY tu.update_id DESC
                LIMIT 1
            """),
            {
                "assignment_id": assignment_id,
                "user_id": user["user_id"],
                "district_id": user["district_id"],
                "department_id": user["department_id"]
            }
        ).mappings().first()

    if not latest or latest["evidence_status"] != "REJECTED":
        raise ValueError("Only rejected evidence can be resubmitted.")

    # Reuse existing file validation and storage
    evidence_path = upload_task_evidence(
        user,
        assignment_id,
        uploaded_file
    )

    # Insert a new evidence submission
    try:

        with engine.begin() as conn:

            conn.execute(
                text("""
                    INSERT INTO task_updates (
                        assignment_id,
                        updated_by,
                        old_status,
                        new_status,
                        remarks,
                        evidence_path,
                        evidence_status
                    )
                    VALUES (
                        :assignment_id,
                        :updated_by,
                        :old_status,
                        :new_status,
                        :remarks,
                        :evidence_path,
                        'SUBMITTED'
                    )
                """),
                {
                    "assignment_id": assignment_id,
                    "updated_by": user["user_id"],
                    "old_status": latest["status"],
                    "new_status": latest["status"],
                    "remarks": clean_remarks,
                    "evidence_path": evidence_path
                }
            )

    except Exception:
        # Do not leave an unused evidence file behind
        (PROJECT_ROOT / evidence_path).unlink(missing_ok=True)
        raise

    return "Corrected evidence submitted successfully."


def get_task_evidence(user):

    require_role(
        user,
        [
            "State Administrator",
            "Department Officer",
            "District Administrator",
            "District Department Officer"
        ]
    )

    role = user["role_name"]

    conditions = []

    params = {}

    if role == "Department Officer":

        conditions.append(
            "ta.department_id = :department_id"
        )

        params["department_id"] = user["department_id"]

    elif role == "District Administrator":

        conditions.append(
            "ta.district_id = :district_id"
        )

        params["district_id"] = user["district_id"]

    elif role == "District Department Officer":

        conditions.extend([
            "ta.assigned_user_id = :user_id",
            "ta.district_id = :district_id",
            "ta.department_id = :department_id"
        ])

        params.update({
            "user_id": user["user_id"],
            "district_id": user["district_id"],
            "department_id": user["department_id"]
        })

    where_clause = ""

    if conditions:
        where_clause = "AND " + " AND ".join(conditions)

    query = text(f"""
         SELECT
            tu.update_id,
            tu.assignment_id,
            ta.district_id,
            ta.department_id,
            tu.evidence_path,
            tu.evidence_status,
            tu.reviewed_by,
            tu.reviewed_at,
            tu.review_remarks,
            tu.remarks,
            tu.new_status,
            tu.updated_at,
            t.action_description,
            d.title AS document_title,
            u.full_name AS uploaded_by

        FROM task_updates tu

        JOIN task_assignments ta
            ON tu.assignment_id = ta.assignment_id

        JOIN tasks t
            ON ta.task_id = t.task_id

        JOIN documents d
            ON t.document_id = d.document_id

        JOIN users u
            ON tu.updated_by = u.user_id

        WHERE tu.evidence_path IS NOT NULL
        {where_clause}

        ORDER BY tu.updated_at DESC
    """)

    with engine.connect() as conn:

        records = conn.execute(
            query,
            params
        ).mappings().all()

    return [dict(record) for record in records]

def get_task_monitoring_summary(user):

    # Only State Administrator can view state-level monitoring
    require_role(user, ["State Administrator"])

    query = text("""
        SELECT
            COUNT(DISTINCT task_id) AS total_tasks,

            COUNT(*) AS total_assignments,

            SUM(
                CASE
                    WHEN status = 'PENDING' THEN 1
                    ELSE 0
                END
            ) AS pending_assignments,

            SUM(
                CASE
                    WHEN status = 'IN_PROGRESS' THEN 1
                    ELSE 0
                END
            ) AS in_progress_assignments,

            SUM(
                CASE
                    WHEN status = 'COMPLETED' THEN 1
                    ELSE 0
                END
            ) AS completed_assignments,

            SUM(
                CASE
                    WHEN status = 'UNASSIGNED' THEN 1
                    ELSE 0
                END
            ) AS unassigned_assignments,

            SUM(
                CASE
                    WHEN due_date < CURDATE()
                    AND status != 'COMPLETED'
                    THEN 1
                    ELSE 0
                END
            ) AS overdue_assignments

        FROM task_assignments
    """)

    with engine.connect() as conn:

        result = conn.execute(query).mappings().first()

    return {
        key: value or 0
        for key, value in result.items()
    }


def get_district_task_monitoring_summary(user):

    # Only District Administrator can view district-level monitoring
    require_role(user, ["District Administrator"])

    district_id = user.get("district_id")

    if district_id is None:
        raise ValueError(
            "District Administrator is not assigned to a district."
        )

    query = text("""
        SELECT
            COUNT(DISTINCT task_id) AS total_tasks,

            COUNT(*) AS total_assignments,

            SUM(
                CASE WHEN status = 'PENDING'
                THEN 1 ELSE 0 END
            ) AS pending_assignments,

            SUM(
                CASE WHEN status = 'IN_PROGRESS'
                THEN 1 ELSE 0 END
            ) AS in_progress_assignments,

            SUM(
                CASE WHEN status = 'COMPLETED'
                THEN 1 ELSE 0 END
            ) AS completed_assignments,

            SUM(
                CASE WHEN status = 'UNASSIGNED'
                THEN 1 ELSE 0 END
            ) AS unassigned_assignments,

            SUM(
                CASE
                    WHEN due_date < CURDATE()
                    AND status != 'COMPLETED'
                    THEN 1 ELSE 0
                END
            ) AS overdue_assignments

        FROM task_assignments

        WHERE district_id = :district_id
    """)

    with engine.connect() as conn:

        result = conn.execute(
            query,
            {"district_id": district_id}
        ).mappings().first()

    return {
        key: value or 0
        for key, value in result.items()
    }


def get_district_assignments(user):

    # Only District Administrator can view district assignments
    require_role(user, ["District Administrator"])

    district_id = user.get("district_id")

    if district_id is None:
        raise ValueError(
            "District Administrator is not assigned to a district."
        )

    query = text("""
        SELECT
            ta.assignment_id,
            ta.task_id,
            ta.status,
            ta.due_date,

            d.district_name,
            dep.department_name,

            t.action_description,

            doc.title AS document_title,

            u.full_name AS assigned_officer

        FROM task_assignments ta

        JOIN districts d
            ON ta.district_id = d.district_id

        JOIN departments dep
            ON ta.department_id = dep.department_id

        JOIN tasks t
            ON ta.task_id = t.task_id

        JOIN documents doc
            ON t.document_id = doc.document_id

        LEFT JOIN users u
            ON ta.assigned_user_id = u.user_id

        WHERE ta.district_id = :district_id

        ORDER BY
            ta.due_date IS NULL,
            ta.due_date,
            ta.assignment_id
    """)

    with engine.connect() as conn:

        assignments = conn.execute(
            query,
            {"district_id": district_id}
        ).mappings().all()

    return [dict(row) for row in assignments]


def get_all_task_assignments(user):

    # Only State Administrator can view all assignments
    require_role(user, ["State Administrator"])

    query = text("""
        SELECT
            ta.assignment_id,
            ta.task_id,
            ta.district_id,
            ta.department_id,
            ta.assigned_user_id,
            ta.status,
            ta.due_date,

            d.district_name,
            dep.department_name,

            t.action_description,

            doc.title AS document_title,

            u.full_name AS assigned_officer

        FROM task_assignments ta

        JOIN districts d
            ON ta.district_id = d.district_id

        JOIN departments dep
            ON ta.department_id = dep.department_id

        JOIN tasks t
            ON ta.task_id = t.task_id

        JOIN documents doc
            ON t.document_id = doc.document_id

        LEFT JOIN users u
            ON ta.assigned_user_id = u.user_id

        ORDER BY
            d.district_name,
            ta.task_id
    """)

    with engine.connect() as conn:

        assignments = conn.execute(
            query
        ).mappings().all()

    return [dict(row) for row in assignments]



def get_eligible_officers_for_assignment(user, assignment_id):

    require_role(user, ["State Administrator"])

    query = text("""
        SELECT
            u.user_id,
            u.full_name
        FROM task_assignments ta
        JOIN users u
            ON u.district_id = ta.district_id
            AND u.department_id = ta.department_id
        WHERE ta.assignment_id = :assignment_id
          AND ta.assigned_user_id IS NULL
          AND ta.status = 'UNASSIGNED'
          AND u.role_id = (SELECT role_id FROM roles WHERE role_name = 'District Department Officer')
          AND u.is_active = 1
        ORDER BY u.full_name
    """)

    with engine.connect() as conn:

        officers = conn.execute(
            query,
            {"assignment_id": assignment_id}
        ).mappings().all()

    return [dict(row) for row in officers]


def assign_task_to_officer(user, assignment_id, officer_id):

    require_role(user, ["State Administrator"])

    with engine.begin() as conn:

        # Check assignment and retrieve its district and department
        assignment = conn.execute(
            text("""
                SELECT
                    assignment_id,
                    district_id,
                    department_id,
                    assigned_user_id,
                    status
                FROM task_assignments
                WHERE assignment_id = :assignment_id
                FOR UPDATE
            """),
            {"assignment_id": assignment_id}
        ).mappings().first()

        if not assignment:
            return "Assignment not found."

        if assignment["assigned_user_id"] is not None:
            return "This assignment already has an officer."

        if assignment["status"] != "UNASSIGNED":
            return "Only unassigned tasks can be assigned."

        # Verify that the selected officer is eligible
        officer = conn.execute(
            text("""
                SELECT user_id, full_name
                FROM users
                WHERE user_id = :officer_id
                  AND role_id = (SELECT role_id FROM roles WHERE role_name = 'District Department Officer')
                  AND is_active = 1
                  AND district_id = :district_id
                  AND department_id = :department_id
            """),
            {
                "officer_id": officer_id,
                "district_id": assignment["district_id"],
                "department_id": assignment["department_id"]
            }
        ).mappings().first()

        if not officer:
            return "Selected officer is not eligible for this assignment."

        # Save assignment
        conn.execute(
            text("""
                UPDATE task_assignments
                SET
                    assigned_user_id = :officer_id,
                    assigned_by = :assigned_by,
                    assigned_at = NOW(),
                    status = 'PENDING'
                WHERE assignment_id = :assignment_id
            """),
            {
                "officer_id": officer_id,
                "assigned_by": user["user_id"],
                "assignment_id": assignment_id
            }
        )

    return f"Task successfully assigned to {officer['full_name']}."


def review_task_evidence(user, update_id, decision, review_remarks=None):

    require_role(user, ["District Administrator"])

    decision = decision.strip().upper()

    if decision not in ["APPROVED", "REJECTED"]:
        return False, "Invalid evidence review decision."

    if decision == "REJECTED" and (
        not review_remarks or not review_remarks.strip()
    ):
        return False, "Remarks are required when rejecting evidence."

    if review_remarks:
        review_remarks = review_remarks.strip()

    with engine.begin() as conn:

        # ---------------------------------------------
        # 1. UPDATE EVIDENCE REVIEW STATUS
        # ---------------------------------------------

        result = conn.execute(
            text("""
                UPDATE task_updates tu

                JOIN task_assignments ta
                    ON tu.assignment_id = ta.assignment_id

                SET
                    tu.evidence_status = :decision,
                    tu.reviewed_by = :reviewed_by,
                    tu.reviewed_at = NOW(),
                    tu.review_remarks = :review_remarks

                WHERE
                    tu.update_id = :update_id
                    AND tu.evidence_path IS NOT NULL
                    AND tu.evidence_status = 'SUBMITTED'
                    AND ta.district_id = :district_id
            """),
            {
                "decision": decision,
                "reviewed_by": user["user_id"],
                "review_remarks": review_remarks,
                "update_id": update_id,
                "district_id": user["district_id"]
            }
        )

        if result.rowcount != 1:
            return False, (
                "Evidence not found, already reviewed, "
                "or outside your assigned district."
            )

        # ---------------------------------------------
        # 2. REOPEN TASK IF EVIDENCE IS REJECTED
        # ---------------------------------------------

        if decision == "REJECTED":

            task_result = conn.execute(
                text("""
                    UPDATE task_assignments ta

                    JOIN task_updates tu
                        ON ta.assignment_id = tu.assignment_id

                    SET ta.status = 'IN_PROGRESS'

                    WHERE
                        tu.update_id = :update_id
                        AND ta.status = 'COMPLETED'
                """),
                {
                    "update_id": update_id
                }
            )

            if task_result.rowcount == 1:
                return True, (
                    "Evidence rejected successfully. "
                    "Task reopened as IN_PROGRESS. "
                    "Officer must correct the work and resubmit evidence."
                )

            return True, (
                "Evidence successfully rejected. "
                "The task was not COMPLETED, so its status remains unchanged."
            )

        # ---------------------------------------------
        # 3. APPROVED EVIDENCE
        # ---------------------------------------------

        return True, "Evidence successfully approved."
