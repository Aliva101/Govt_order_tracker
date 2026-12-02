"""District and department lists used by forms and filters."""

from sqlalchemy import text

from database.connection import engine


def get_district_options():

    with engine.connect() as conn:

        districts = conn.execute(
            text("""
                SELECT district_id, district_name
                FROM districts
                ORDER BY district_name
            """)
        ).mappings().all()

    return {
        district["district_name"]: district["district_id"]
        for district in districts
    }


def get_department_options():

    with engine.connect() as conn:

        departments = conn.execute(
            text("""
                SELECT department_id, department_name
                FROM departments
                ORDER BY department_name
            """)
        ).mappings().all()

    return {
        department["department_name"]: department["department_id"]
        for department in departments
    }
