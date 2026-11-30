
import bcrypt

from sqlalchemy import text
from database.connection import engine


def authenticate_user(email, password):

    # Step 1: Find the user by email
    with engine.connect() as conn:

        user = conn.execute(
            text("""
                SELECT
                    u.user_id,
                    u.full_name,
                    u.email,
                    u.password_hash,
                    u.is_active,
                    u.role_id,
                    r.role_name,
                    u.state_id,
                    u.district_id,
                    u.department_id
                FROM users u
                JOIN roles r
                    ON u.role_id = r.role_id
                WHERE u.email = :email
            """),
            {"email": email.strip().lower()}
        ).mappings().first()

    # Step 2: Check whether the user exists
    if user is None:
        return None

    # Step 3: Check whether the account is active
    if not user["is_active"]:
        return None

    # Step 4: Verify the password
    password_hash = user["password_hash"].encode("utf-8")

    password_valid = bcrypt.checkpw(
        password.encode("utf-8"),
        password_hash
    )

    if not password_valid:
        return None

    # Step 5: Return safe user information
    return {
        "user_id": user["user_id"],
        "full_name": user["full_name"],
        "email": user["email"],
        "role_id": user["role_id"],
        "role_name": user["role_name"],
        "state_id": user["state_id"],
        "district_id": user["district_id"],
        "department_id": user["department_id"]
    }
