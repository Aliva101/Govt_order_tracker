
import getpass
import bcrypt

from sqlalchemy import text
from database.connection import engine


def create_admin():
    print("Create State Administrator")

    full_name = input("Enter administrator name: ").strip()
    email = input("Enter administrator email: ").strip().lower()
    password = getpass.getpass("Enter administrator password: ")
    confirm_password = getpass.getpass("Confirm password: ")

    if not full_name or not email or not password:
        print("All fields are required.")
        return

    if password != confirm_password:
        print("Passwords do not match.")
        return

    if len(password) < 8:
        print("Password must contain at least 8 characters.")
        return

    password_hash = bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")

    with engine.begin() as conn:
        existing_user = conn.execute(
            text("SELECT user_id FROM users WHERE email = :email"),
            {"email": email}
        ).first()

        if existing_user:
            print("A user with this email already exists.")
            return

        conn.execute(
            text("""
                INSERT INTO users (
                    role_id,
                    state_id,
                    full_name,
                    email,
                    password_hash
                )
                VALUES (
                    1, 1, :full_name, :email, :password_hash
                )
            """),
            {
                "full_name": full_name,
                "email": email,
                "password_hash": password_hash
            }
        )

    print("State Administrator created successfully!")


if __name__ == "__main__":
    create_admin()
