
import bcrypt
from sqlalchemy import text

from database.connection import engine
from modules.authorization import require_role


# =====================================================
# CREATE USER
# =====================================================

def create_user(
    creator,
    full_name,
    email,
    password,
    role_name,
    district_id=None,
    department_id=None
):
    require_role(creator, ["State Administrator"])

    full_name = full_name.strip()
    email = email.strip().lower()

    if not full_name or not email or not password:
        raise ValueError("All required fields must be filled.")

    if len(password) < 8:
        raise ValueError("Password must contain at least 8 characters.")

    allowed_roles = [
        "Department Officer",
        "District Administrator",
        "District Department Officer",
        "Field Officer"
    ]

    if role_name not in allowed_roles:
        raise ValueError("Invalid role selected.")

    if role_name == "Department Officer":
        if department_id is None or district_id is not None:
            raise ValueError(
                "Department Officer requires a department only."
            )

    elif role_name == "District Administrator":
        if district_id is None or department_id is not None:
            raise ValueError(
                "District Administrator requires a district only."
            )

    elif role_name in ["District Department Officer", "Field Officer"]:
        if district_id is None or department_id is None:
            raise ValueError(
                "This role requires both district and department."
            )

    password_hash = bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")

    with engine.begin() as conn:

        role = conn.execute(
            text("""
                SELECT role_id
                FROM roles
                WHERE role_name = :role_name
            """),
            {"role_name": role_name}
        ).first()

        if role is None:
            raise ValueError("Selected role does not exist.")

        existing_user = conn.execute(
            text("""
                SELECT user_id
                FROM users
                WHERE email = :email
            """),
            {"email": email}
        ).first()

        if existing_user:
            raise ValueError("This email is already registered.")

        conn.execute(
            text("""
                INSERT INTO users (
                    role_id,
                    state_id,
                    district_id,
                    department_id,
                    full_name,
                    email,
                    password_hash
                )
                VALUES (
                    :role_id,
                    :state_id,
                    :district_id,
                    :department_id,
                    :full_name,
                    :email,
                    :password_hash
                )
            """),
            {
                "role_id": role.role_id,
                "state_id": creator["state_id"],
                "district_id": district_id,
                "department_id": department_id,
                "full_name": full_name,
                "email": email,
                "password_hash": password_hash
            }
        )

    return "User created successfully!"


# =====================================================
# GET ALL USERS
# =====================================================


# =====================================================
# GET ALL USERS
# =====================================================

def get_all_users(requester):

    require_role(requester, ["State Administrator"])

    with engine.connect() as conn:

        users = conn.execute(
            text("""
                SELECT
                    u.user_id,
                    u.full_name,
                    u.email,
                    r.role_name,
                    dist.district_name,
                    d.department_name,
                    u.is_active
                FROM users u

                JOIN roles r
                    ON u.role_id = r.role_id

                LEFT JOIN districts dist
                    ON u.district_id = dist.district_id

                LEFT JOIN departments d
                    ON u.department_id = d.department_id

                ORDER BY u.user_id
            """)
        ).mappings().all()

    return [dict(user) for user in users]


# =====================================================
# ACTIVATE / DEACTIVATE USER
# =====================================================

def update_user_status(requester, user_id, is_active):

    require_role(requester, ["State Administrator"])

    if not isinstance(is_active, bool):
        raise ValueError("Invalid account status.")

    if requester["user_id"] == user_id and not is_active:
        raise ValueError("You cannot deactivate your own account.")

    with engine.begin() as conn:

        result = conn.execute(
            text("""
                UPDATE users
                SET is_active = :is_active
                WHERE user_id = :user_id
            """),
            {
                "is_active": is_active,
                "user_id": user_id
            }
        )

        if result.rowcount == 0:
            raise ValueError("User account not found.")

    if is_active:
        return "User account activated successfully!"

    return "User account deactivated successfully!"
