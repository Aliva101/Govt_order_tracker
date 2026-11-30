
from getpass import getpass
from modules.authentication import authenticate_user

print("===== Government Order Tracker Login Test =====")

email = input("Enter administrator email: ").strip()
password = getpass("Enter administrator password: ")

user = authenticate_user(email, password)

if user:
    print("\nLogin successful!")
    print("Name:", user["full_name"])
    print("Role:", user["role_name"])
    print("Email:", user["email"])
else:
    print("\nLogin failed! Invalid email or password, or account is inactive.")
