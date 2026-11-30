
from getpass import getpass
from modules.authentication import authenticate_user

print("===== Department Officer Login Test =====")

email = input("Enter officer email: ").strip()
password = getpass("Enter officer password: ")

user = authenticate_user(email, password)

if user:
    print("\nLogin successful!")
    print("Name:", user["full_name"])
    print("Role:", user["role_name"])
    print("Email:", user["email"])
    print("Department ID:", user["department_id"])
else:
    print("\nLogin failed!")
