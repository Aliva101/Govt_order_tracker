"""User Management page."""

import pandas as pd
import streamlit as st

from modules.user_management import (
    create_user,
    get_all_users,
    update_user_status
)
from services.lookups import get_department_options, get_district_options
from ui.components import kpi


def user_management_page(user):

    st.title("User Management")

    st.caption("Manage system users and access rights")

    users_tab, create_tab = st.tabs(["Registered Users", "Add New User"])

    # ---------------------------------------------
    # ADD NEW USER TAB
    # ---------------------------------------------

    with create_tab:

        form_col, help_col = st.columns([1.4, 1])

        with help_col:

            st.info(
                "**Account rules**\n\n"
                "- Department Officer: needs a department\n"
                "- District Administrator: needs a district\n"
                "- District Department Officer: needs a district and a department\n"
                "- Passwords must have at least 8 characters"
            )

        with form_col:

                # ---------------------------------------------
                # CREATE USER
                # ---------------------------------------------

                st.subheader("Add New User")

                # Fetch available districts and departments
                district_options = get_district_options()
                department_options = get_department_options()

                # Basic user information
                full_name = st.text_input(
                    "Full Name",
                    key="new_user_full_name"
                )

                email = st.text_input(
                    "Email Address",
                    key="new_user_email"
                )

                password = st.text_input(
                    "Password",
                    type="password",
                    key="new_user_password"
                )

                confirm_password = st.text_input(
                    "Confirm Password",
                    type="password",
                    key="new_user_confirm_password"
                )

                # Select officer role
                role_name = st.selectbox(
                    "Select Officer Role",
                    [
                        "Department Officer",
                        "District Administrator",
                        "District Department Officer"
                    ],
                    key="new_user_role"
                )

                # Initially, no district or department is selected
                district_id = None
                department_id = None

                # Show department dropdown for relevant roles
                if role_name in [
                    "Department Officer",
                    "District Department Officer",
                    "Field Officer"
                ]:

                    department_name = st.selectbox(
                        "Select Department",
                        list(department_options.keys()),
                        key="new_user_department"
                    )

                    department_id = department_options[department_name]

                # Show district dropdown for relevant roles
                if role_name in [
                    "District Administrator",
                    "District Department Officer",
                    "Field Officer"
                ]:

                    district_name = st.selectbox(
                        "Select District",
                        list(district_options.keys()),
                        key="new_user_district"
                    )

                    district_id = district_options[district_name]

                # Create account button
                if st.button("Create User", width="stretch"):

                    if not full_name.strip() or not email.strip() or not password:
                        st.error("Please fill in all required fields.")

                    elif password != confirm_password:
                        st.error("Passwords do not match.")

                    elif len(password) < 8:
                        st.error("Password must contain at least 8 characters.")

                    elif (
                        role_name in [
                            "Department Officer",
                            "District Department Officer",
                            "Field Officer"
                        ]
                        and department_id is None
                    ):
                        st.error("Please select a department.")

                    elif (
                        role_name in [
                            "District Administrator",
                            "District Department Officer",
                            "Field Officer"
                        ]
                        and district_id is None
                    ):
                        st.error("Please select a district.")

                    else:
                        try:

                            result = create_user(
                                creator=user,
                                full_name=full_name,
                                email=email,
                                password=password,
                                role_name=role_name,
                                district_id=district_id,
                                department_id=department_id
                            )

                            st.success(result)

                        except Exception as e:
                            st.error(str(e))

    # ---------------------------------------------
    # REGISTERED USERS TAB
    # ---------------------------------------------

    with users_tab:


            # ---------------------------------------------


            try:

                users = get_all_users(user)

                if not users:

                    st.info("No registered users found.")

                else:

                    users_df = pd.DataFrame(users)
            
                    # -----------------------------------------
                    # SUMMARY METRICS
                    # -----------------------------------------

                    total_users = len(users_df)

                    active_users = int(
                        users_df["is_active"].astype(bool).sum()
                    )

                    inactive_users = total_users - active_users

                    col1, col2, col3 = st.columns(3)

                    kpi(col1, "Total Users", total_users)
                    kpi(col2, "Active Users", active_users)
                    kpi(col3, "Inactive Users", inactive_users)


                    # -----------------------------------------
                    # SEARCH AND FILTERS
                    # -----------------------------------------


                    search_col, role_col = st.columns([2, 1])

                    with search_col:

                        search_text = st.text_input(
                            "Search by name or email",
                            placeholder="Enter name or email..."
                        ).strip().lower()

                    with role_col:

                        role_options = sorted(
                            users_df["role_name"].dropna().unique().tolist()
                        )

                        selected_role = st.selectbox(
                            "Filter by Role",
                            ["All Roles"] + role_options
                        )

                    district_col, department_col, status_col = st.columns(3)

                    with district_col:

                        district_options = sorted(
                            users_df["district_name"].dropna().unique().tolist()
                        )

                        selected_district = st.selectbox(
                            "Filter by District",
                            ["All Districts"] + district_options
                        )

                    with department_col:

                        department_options = sorted(
                            users_df["department_name"].dropna().unique().tolist()
                        )
                        department_options = (
                            ["No Department Assigned"] + department_options
                        )

                        selected_department = st.selectbox(
                            "Filter by Department",
                            ["All Departments"] + department_options
                        )

                    with status_col:

                        selected_status = st.selectbox(
                            "Account Status",
                            ["All", "Active", "Inactive"]
                        )

                    # -----------------------------------------
                    # APPLY FILTERS
                    # -----------------------------------------

                    filtered_df = users_df.copy()

                    if search_text:

                        filtered_df = filtered_df[
                            filtered_df["full_name"].str.lower().str.contains(
                                search_text, na=False
                            )
                            |
                            filtered_df["email"].str.lower().str.contains(
                                search_text, na=False
                            )
                        ]

                    if selected_role != "All Roles":

                        filtered_df = filtered_df[
                            filtered_df["role_name"] == selected_role
                        ]

                    if selected_district != "All Districts":

                        filtered_df = filtered_df[
                            filtered_df["district_name"] == selected_district
                        ]

                    if selected_department == "No Department Assigned":

                        filtered_df = filtered_df[
                            filtered_df["department_name"].isna()
                        ]

                    elif selected_department != "All Departments":

                        filtered_df = filtered_df[
                            filtered_df["department_name"] == selected_department
                        ]

                    if selected_status == "Active":

                        filtered_df = filtered_df[
                            filtered_df["is_active"].astype(bool)
                        ]

                    elif selected_status == "Inactive":

                        filtered_df = filtered_df[
                            ~filtered_df["is_active"].astype(bool)
                        ]


                    # -----------------------------------------
                    # PAGINATION
                    # -----------------------------------------


                    total_filtered = len(filtered_df)

                    st.write(
                        f"Showing {total_filtered} matching user(s)."
                    )

                    page_size = st.selectbox(
                        "Records per page",
                        [10, 20, 50],
                        index=0,
                        key="user_page_size"
                    )

                    total_pages = max(
                        1,
                        (total_filtered + page_size - 1) // page_size
                    )

                    page_col, info_col = st.columns([1, 3])

                    with page_col:

                        current_page = st.selectbox(
                            "Page",
                            list(range(1, total_pages + 1)),
                            format_func=lambda p: f"Page {p} of {total_pages}",
                            key="user_directory_page"
                        )

                    start_index = (current_page - 1) * page_size

                    page_df = filtered_df.iloc[
                        start_index:start_index + page_size
                    ].copy()

                    # -----------------------------------------
                    # DISPLAY TABLE
                    # -----------------------------------------

                    display_df = page_df[
                        [
                            "user_id",
                            "full_name",
                            "email",
                            "role_name",
                            "district_name",
                            "department_name",
                            "is_active"
                        ]
                    ].copy()

                    display_df["is_active"] = display_df[
                        "is_active"
                    ].apply(
                        lambda value: "🟢 Active" if bool(value) else "🔴 Inactive"
                    )

                    display_df.columns = [
                        "User ID",
                        "Full Name",
                        "Email",
                        "Role",
                        "District",
                        "Department",
                        "Status"
                    ]

                    st.dataframe(
                        display_df,
                        hide_index=True,
                        width="stretch"
                    )

                    # -----------------------------------------
                    # ACCOUNT STATUS MANAGEMENT
                    # -----------------------------------------

                    st.divider()

                    st.subheader("Manage Account Status")

                    manageable_users = [
                        officer for officer in users
                        if officer["email"] != user["email"]
                    ]

                    if manageable_users:

                        user_options = {
                            f"{officer['full_name']} ({officer['email']})":
                            officer
                            for officer in manageable_users
                        }

                        selected_user_label = st.selectbox(
                            "Select User Account",
                            list(user_options.keys())
                        )

                        selected_user = user_options[selected_user_label]

                        current_status = bool(
                            selected_user["is_active"]
                        )

                        if current_status:

                            st.success("Account is currently Active.")
                            button_label = "Deactivate Account"

                        else:

                            st.warning("Account is currently Inactive.")
                            button_label = "Activate Account"

                        if st.button(
                            button_label,
                            width="stretch"
                        ):

                            result = update_user_status(
                                requester=user,
                                user_id=selected_user["user_id"],
                                is_active=not current_status
                            )

                            st.success(result)
                            st.rerun()

                    else:

                        st.info("No other user accounts available to manage.")

            except Exception as e:

                st.error(
                    f"Unable to load registered users: {e}"
                )
