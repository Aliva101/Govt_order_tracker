
def has_role(user, allowed_roles):

    """
    Check whether the logged-in user has an allowed role.

    user: Logged-in user's information
    allowed_roles: Roles permitted to access a feature
    """

    if user is None:
        return False

    return user["role_name"] in allowed_roles


def require_role(user, allowed_roles):

    """
    Verify whether a user is allowed to perform an operation.

    Raises PermissionError if access is not allowed.
    """

    if user is None:
        raise PermissionError("Please log in first.")

    if user["role_name"] not in allowed_roles:
        raise PermissionError(
            "You are not authorized to perform this operation."
        )

    return True

