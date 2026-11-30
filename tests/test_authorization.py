
from modules.authorization import has_role

from modules.authorization import require_role


# Simulate five different users
users = [
    {"full_name": "Admin User", "role_name": "State Administrator"},
    {"full_name": "Department User", "role_name": "Department Officer"},
    {"full_name": "District Admin", "role_name": "District Administrator"},
    {"full_name": "District Officer", "role_name": "District Department Officer"},
    {"full_name": "Field User", "role_name": "Field Officer"}
]


# Only State Administrator can access User Management
allowed_roles = ["State Administrator"]

print("===== User Management Access Test =====")

for user in users:

    access = has_role(user, allowed_roles)

    if access:
        print(user["role_name"], "-> Access Granted")
    else:
        print(user["role_name"], "-> Access Denied")

print("\n===== Operation Security Test =====")

admin_user = {
    "full_name": "System Administrator",
    "role_name": "State Administrator"
}

field_user = {
    "full_name": "Field Officer",
    "role_name": "Field Officer"
}

# Test 1: Administrator tries to manage users
try:
    require_role(admin_user, ["State Administrator"])
    print("State Administrator -> User Management: Access Granted")

except PermissionError as e:
    print("Access Denied:", e)


# Test 2: Field Officer tries to manage users
try:
    require_role(field_user, ["State Administrator"])
    print("Field Officer -> User Management: Access Granted")

except PermissionError as e:
    print("Field Officer -> User Management: Access Denied")
