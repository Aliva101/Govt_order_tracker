
from getpass import getpass

from modules.authentication import authenticate_user
from modules.user_management import create_user

print("===== User Management Test =====")

# Login as State Administrator
admin_email = input("Administrator email: ").strip()
admin_password = getpass("Administrator password: ")

admin = authenticate_user(admin_email, admin_password)

if not admin:
    print("Administrator login failed.")
    raise SystemExit

print("\nAdministrator authenticated successfully.")

# Enter new officer details
full_name = input("New officer name: ").strip()
email = input("New officer email: ").strip()
password = getpass("New officer password: ")

try:
    result = create_user(
        creator=admin,
        full_name=full_name,
        email=email,
        password=password,
        role_name="Department Officer",
        department_id=1
    )

    print("\n", result)

except (ValueError, PermissionError) as error:
    print("\nUser creation failed:", error)
