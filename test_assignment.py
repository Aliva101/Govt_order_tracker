from database.connection import engine
from sqlalchemy import text

with engine.connect() as conn:

    print("ACTIVE DISTRICT DEPARTMENT OFFICERS:")

    officers = conn.execute(text("""
        SELECT
            user_id,
            full_name,
            district_id,
            department_id
        FROM users
        WHERE role_id = (SELECT role_id FROM roles WHERE role_name = 'District Department Officer')
          AND is_active = 1
    """)).fetchall()

    for officer in officers:
        print(officer)

    print("\nUNASSIGNED ASSIGNMENTS:")

    assignments = conn.execute(text("""
        SELECT
            assignment_id,
            district_id,
            department_id
        FROM task_assignments
        WHERE status = 'UNASSIGNED'
        LIMIT 10
    """)).fetchall()

    for assignment in assignments:
        print(assignment)