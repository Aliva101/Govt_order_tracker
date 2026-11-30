import streamlit as st

from modules.authentication import authenticate_user
from database.connection import engine
from sqlalchemy import text
from pathlib import Path
from modules.user_management import (
    create_user,
    get_all_users,
    update_user_status
)
from modules.document_management import (
    upload_document,
    get_all_documents,
    get_document_extracted_text
)
import pandas as pd

from modules.extraction_management import (
    get_pending_extractions,
    get_extraction_details,
    save_reviewed_extraction,
    update_extraction_review_status
)

from modules.task_management import (
    get_officer_assignments,
    update_assignment_progress,
    upload_task_evidence,
    get_task_evidence,
    get_task_monitoring_summary,
    get_all_task_assignments,
    assign_task_to_officer,
    get_eligible_officers_for_assignment,
    get_district_task_monitoring_summary,
    get_district_assignments,
    get_district_task_monitoring_summary,
    get_district_assignments,
    review_task_evidence,
    resubmit_task_evidence,
    get_approved_extraction_for_task_creation,
    create_tasks_from_approved_extraction
)
from modules.authorization import require_role
import re
# =====================================================
# APPLICATION THEME (colours, sidebar, buttons)
# =====================================================
NAVY = "#0B2A5B"
BLUE = "#1F6FEB"
BORDER = "#E3E9F2"
TEXT = "#0F1B33"
MUTED = "#5B6B85"

_CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, .stApp, [class*="css"] {{ font-family: 'Inter', sans-serif; }}
.stApp {{ background:#FFFFFF; color:{TEXT}; }}
#MainMenu, footer {{ visibility:hidden; }}
header[data-testid="stHeader"] {{ background:transparent; }}
.block-container {{ padding:1.2rem 2rem 2rem 2rem; max-width:1450px; }}

/* Headings */
h1 {{ color:{TEXT} !important; font-size:1.5rem !important; font-weight:700 !important; }}
h2, h3 {{ color:{TEXT} !important; font-weight:600 !important; }}
p, label {{ color:{MUTED}; }}

/* ---------- Sidebar ---------- */
[data-testid="stSidebar"] {{ background:{NAVY}; border-right:0; }}
[data-testid="stSidebar"] * {{ color:#E8EEF9; }}
.brand {{ display:flex; gap:.7rem; align-items:center; padding:.2rem 0 1rem 0;
    border-bottom:1px solid rgba(255,255,255,.14); margin-bottom:1rem; }}
.brand .logo {{ width:42px; height:42px; border-radius:50%; background:#fff;
    display:flex; align-items:center; justify-content:center; font-weight:700; color:{NAVY} !important; }}
.brand .t1 {{ font-weight:600; font-size:.95rem; line-height:1.15; }}
.brand .t2 {{ font-size:.72rem; opacity:.75; line-height:1.25; }}
.role-tag {{ font-size:.72rem; opacity:.7; margin:0 0 .4rem .3rem; }}

/* Radio -> navigation items */
[data-testid="stSidebar"] div[role="radiogroup"] {{ gap:2px; }}
[data-testid="stSidebar"] div[role="radiogroup"] label {{
    padding:.5rem .8rem; border-radius:6px; width:100%; cursor:pointer; }}
[data-testid="stSidebar"] label[data-baseweb="radio"] > *:not(input):not(:has([data-testid="stMarkdownContainer"])) {{ display:none !important; }}
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] {{ display:none; }}
[data-testid="stSidebar"] div[role="radiogroup"] label:hover {{ background:rgba(255,255,255,.08); }}
[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {{ background:{BLUE}; }}
[data-testid="stSidebar"] div[role="radiogroup"] label p {{ font-weight:500; font-size:.92rem; }}

/* ---------- Top bar ---------- */
.topbar {{ display:flex; justify-content:space-between; align-items:center;
    border-bottom:1px solid {BORDER}; padding-bottom:.6rem; margin-bottom:1rem; }}
.topbar .dept {{ font-size:.85rem; color:{MUTED}; }}
.topbar .user {{ font-size:.8rem; color:{MUTED}; border:1px solid {BORDER};
    border-radius:999px; padding:.25rem .8rem; }}

/* ---------- Metric cards ---------- */
[data-testid="stMetric"] {{ background:#F5F8FC; border:1px solid {BORDER};
    border-left:4px solid {BLUE}; padding:.8rem 1rem; border-radius:10px; }}
[data-testid="stMetricLabel"] p {{ font-size:.8rem; color:{MUTED}; }}
[data-testid="stMetricValue"] {{ color:{TEXT}; font-weight:700; font-size:1.6rem; }}

/* ---------- Buttons ---------- */
.stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {{
    border-radius:6px; font-weight:600; min-height:40px; border:1px solid {BORDER}; }}
button[kind^="primary"], [data-testid^="stBaseButton-primary"] {{ background:{BLUE} !important; border:0 !important; color:#fff !important; }}
button[kind^="primary"] *, [data-testid^="stBaseButton-primary"] * {{ color:#fff !important; }}
button[kind^="primary"]:hover, [data-testid^="stBaseButton-primary"]:hover {{ background:#1859BD !important; }}
.stButton > button:hover {{ border-color:{BLUE}; color:{BLUE}; }}
[data-testid="stSidebar"] .stButton > button {{ background:transparent; border:1px solid rgba(255,255,255,.35); }}
[class*="st-key-nav_"] button {{ justify-content:flex-start; text-align:left; border:0 !important;
    background:transparent; padding:.55rem .9rem; }}
[class*="st-key-nav_"] button:hover {{ background:rgba(255,255,255,.10) !important; }}
[class*="st-key-nav_"] button[kind^="primary"], [class*="st-key-nav_"] [data-testid^="stBaseButton-primary"] {{ background:{BLUE} !important; }}
[data-testid="stSidebar"] .stButton > button p {{ color:#fff !important; }}

/* ---------- Inputs, tables, tabs, alerts ---------- */
.stTextInput input, .stTextArea textarea, .stSelectbox div[data-baseweb="select"] {{ border-radius:6px; }}
[data-testid="stDataFrame"], [data-testid="stTable"] {{
    border:1px solid {BORDER}; border-radius:10px; overflow:hidden; }}
[data-baseweb="tab-list"] {{ gap:.5rem; }}
[data-baseweb="tab"] {{ font-weight:600; }}
[data-testid="stVerticalBlockBorderWrapper"] {{ border-radius:10px; border-color:{BORDER}; }}
[data-testid="stAlert"] {{ border-radius:8px; }}
hr {{ border-color:{BORDER}; }}
[data-baseweb="tab-highlight"] {{ background-color:{BLUE} !important; }}
[data-baseweb="tab"][aria-selected="true"] p {{ color:{BLUE} !important; }}
[data-baseweb="input"]:focus-within, [data-baseweb="select"]:focus-within, [data-baseweb="textarea"]:focus-within {{ border-color:{BLUE} !important; }}

/* Hide Deploy button / toolbar */
[data-testid="stToolbar"], .stDeployButton {{ display:none !important; }}

/* ---------- Login ---------- */
.login-hero {{ text-align:center; margin:3rem 0 1.2rem 0; }}
.login-hero .logo {{ width:64px; height:64px; border-radius:50%; background:{NAVY}; color:#fff;
    display:inline-flex; align-items:center; justify-content:center; font-weight:700; font-size:1.2rem; }}
.login-hero h2 {{ margin:.8rem 0 .2rem 0; font-size:1.35rem !important; }}
.login-hero p {{ margin:0; font-size:.88rem; }}
[data-testid="stForm"] {{ border:1px solid {BORDER}; border-radius:12px; padding:1.4rem;
    box-shadow:0 4px 18px rgba(11,42,91,.07); }}
</style>
"""


def apply_theme():
    st.markdown(_CSS, unsafe_allow_html=True)


def app_header():
    """Slim top bar shown on every screen."""
    user = st.session_state.get("user")
    chip = ""
    if user:
        chip = f'<div class="user">Welcome, {user["full_name"]}</div>'
    st.markdown(
        '<div class="topbar"><div class="dept">Government of Odisha &nbsp;|&nbsp; '
        'School &amp; Mass Education Department</div>' + chip + '</div>',
        unsafe_allow_html=True)


def sidebar_brand(role_label: str):
    st.markdown(
        '<div class="brand"><div class="logo">OD</div><div>'
        '<div class="t1">Odisha Government</div>'
        '<div class="t2">Government Order &amp; Document Tracker</div></div></div>'
        f'<div class="role-tag">{role_label}</div>',
        unsafe_allow_html=True)


def login_hero():
    st.markdown(
        '<div class="login-hero"><div class="logo">OD</div>'
        '<h2>Government Order &amp; Document Tracker</h2>'
        '<p>Sign in with your official account to continue</p></div>',
        unsafe_allow_html=True)


# =====================================================
# FETCH DISTRICTS AND DEPARTMENTS
# =====================================================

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


# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="Government Order Tracker",
    page_icon="📁",
    layout="wide"
)


# =====================================================
# SESSION STATE
# =====================================================

if "user" not in st.session_state:
    st.session_state.user = None

if "show_user_management" not in st.session_state:
    st.session_state.show_user_management = False

if "show_document_upload" not in st.session_state:
    st.session_state.show_document_upload = False

if "show_document_list" not in st.session_state:
    st.session_state.show_document_list = False

if "show_ai_review" not in st.session_state:
    st.session_state.show_ai_review = False

if "show_assignment_management" not in st.session_state:
    st.session_state.show_assignment_management = False
    
if "selected_document_id" not in st.session_state:
    st.session_state.selected_document_id = None


# =====================================================
# PROFESSIONAL APPLICATION THEME
# =====================================================

apply_theme()

# =====================================================
# APPLICATION HEADER
# =====================================================

app_header()


# =====================================================
# USER MANAGEMENT PAGE
# =====================================================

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
                        "District Department Officer",
                        "Field Officer"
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

                    col1.metric("Total Users", total_users)
                    col2.metric("Active Users", active_users)
                    col3.metric("Inactive Users", inactive_users)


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



# =====================================================
# ROLE DASHBOARDS
# =====================================================

# =====================================================

def _status_label(value):
    """Readable status with a coloured dot, e.g. 'EXTRACTED' -> '🟢 Extracted'."""
    key = str(value or "").upper()
    label = str(value or "-").replace("_", " ").title()

    if key in ("EXTRACTED", "APPROVED", "COMPLETED"):
        icon = "🟢"
    elif key in ("FAILED", "REJECTED", "ERROR", "UNASSIGNED"):
        icon = "🔴"
    elif key in ("UPLOADED", "PROCESSING", "IN_PROGRESS"):
        icon = "🔵"
    elif key in ("PENDING", "PENDING_REVIEW"):
        icon = "🟠"
    else:
        icon = "⚪"

    return f"{icon} {label}"


def _documents_table(documents):
    """Turn document records into a clean table for display."""
    df = pd.DataFrame(documents)

    for column in ("issue_date", "upload_date"):
        df[column] = pd.to_datetime(
            df[column], errors="coerce"
        ).dt.strftime("%d %b %Y")

    df["processing_status"] = df["processing_status"].apply(_status_label)

    df = df[[
        "title", "order_number", "category",
        "issue_date", "upload_date", "processing_status"
    ]]

    df.columns = [
        "Document", "Order No.", "Category",
        "Issue Date", "Uploaded On", "Status"
    ]

    return df


# =====================================================
# DOCUMENT PROCESSING (PDF text + AI extraction)
# =====================================================

def get_documents_awaiting_ai(user):
    """Documents that do not have an AI extraction yet."""

    require_role(user, ["State Administrator"])

    with engine.connect() as conn:
        rows = conn.execute(
            text("""
                SELECT
                    d.document_id,
                    d.title,
                    d.order_number,
                    d.processing_status
                FROM documents d
                WHERE NOT EXISTS (
                    SELECT 1
                    FROM extracted_data e
                    WHERE e.document_id = d.document_id
                      AND e.review_status <> 'REJECTED'
                )
                ORDER BY d.document_id DESC
            """)
        ).mappings().all()

    return [dict(row) for row in rows]


def process_document(user, document_id):
    """Read the PDF text, run the local AI, and save the result for review."""

    require_role(user, ["State Administrator"])

    # Imported here so the app still opens if the AI package has a problem
    from modules.pdf_extraction import extract_and_save_document_text
    from modules.ai_extraction import extract_information_with_ai
    from modules.extraction_management import save_ai_extraction

    with engine.connect() as conn:

        already = conn.execute(
            text("""
                SELECT COUNT(*)
                FROM extracted_data
                WHERE document_id = :d
                  AND review_status <> 'REJECTED'
            """),
            {"d": document_id}
        ).scalar_one()

        stored_text = conn.execute(
            text("""
                SELECT extracted_text
                FROM documents
                WHERE document_id = :d
            """),
            {"d": document_id}
        ).scalar_one_or_none()

    if already:
        raise ValueError(
            "AI extraction has already been created for this document."
        )

    # Step 1: PDF text (skipped if it was already saved)
    if not stored_text or not str(stored_text).strip():
        extract_and_save_document_text(document_id, user)

    document_text = get_document_extracted_text(
        user,
        document_id
    )["extracted_text"]

    # Step 2: AI extraction (local Ollama model)
    ai_data = extract_information_with_ai(document_text)

    # Step 3: save for human review
    return save_ai_extraction(user, document_id, ai_data)


def _processing_section(user):
    """List documents still waiting for AI extraction, with a Run button."""

    try:
        waiting = get_documents_awaiting_ai(user)
    except Exception as error:
        st.error(f"Unable to check documents: {error}")
        return

    if not waiting:
        return

    st.subheader("Waiting for AI extraction")

    st.caption(
        "Click Run to read the PDF and extract the order details. "
        "Documents whose extraction was rejected also appear here, so you "
        "can run the AI again. This can take a minute or two."
    )

    for record in waiting:

        info_col, button_col = st.columns([3, 1], vertical_alignment="center")

        info_col.write(
            f"**{record['title']}** "
            f"({record['order_number'] or 'no order number'})"
        )

        if button_col.button(
            "Run AI extraction",
            type="primary",
            width="stretch",
            key=f"process_{record['document_id']}"
        ):

            try:

                with st.spinner(
                    "Reading the PDF and extracting information with AI..."
                ):
                    process_document(user, record["document_id"])

                st.session_state.upload_flash = (
                    "success",
                    "AI extraction complete. Open AI Review & Approval "
                    "to verify the extracted details."
                )

                st.rerun()

            except Exception as error:

                st.error(f"Extraction failed: {error}")


def document_upload_page(user):

    st.title("Upload Government Orders")

    st.caption("Upload PDF documents for AI extraction")

    flash = st.session_state.pop("upload_flash", None)

    if flash:
        getattr(st, flash[0])(flash[1])

    form_col, guide_col = st.columns([1.5, 1])

    with guide_col:

        st.info(
            "**Upload guidelines**\n\n"
            "- Use clear PDFs with selectable text (not photos or scans)\n"
            "- Enter the order number exactly as printed\n"
            "- Include all pages of the order\n"
            "- After upload, open **AI Review & Approval** to verify "
            "the extracted details"
        )

    with form_col:

        with st.form("document_upload_form"):

            title = st.text_input("Document Title")

            order_number = st.text_input("Order Number")

            issuing_authority = st.text_input("Issuing Authority")

            category = st.selectbox(
                "Document Category",
                [
                    "Government Order",
                    "Circular",
                    "Notification",
                    "Office Order",
                    "Other"
                ]
            )

            # Fetch departments from MySQL
            with engine.connect() as conn:
                departments = conn.execute(
                    text("""
                        SELECT department_id, department_name
                        FROM departments
                        ORDER BY department_name
                    """)
                ).mappings().all()

            department_options = {
                department["department_name"]: department["department_id"]
                for department in departments
            }

            selected_department = st.selectbox(
                "Department",
                list(department_options.keys())
            )

            issue_date = st.date_input("Issue Date")

            uploaded_file = st.file_uploader(
                "Select Government PDF",
                type=["pdf"]
            )

            submit = st.form_submit_button(
                "Upload Document",
                type="primary",
                width="stretch"
            )

            if submit:

                try:

                    result = upload_document(
                        user=user,
                        uploaded_file=uploaded_file,
                        department_id=department_options[selected_department],
                        title=title,
                        order_number=order_number,
                        issuing_authority=issuing_authority,
                        category=category,
                        issue_date=issue_date
                    )

                    st.success(result)

                    with engine.connect() as conn:
                        new_document_id = conn.execute(
                            text("""
                                SELECT document_id
                                FROM documents
                                WHERE uploaded_by = :u
                                ORDER BY document_id DESC
                                LIMIT 1
                            """),
                            {"u": user["user_id"]}
                        ).scalar_one()

                    try:

                        with st.spinner(
                            "Reading the PDF and extracting information "
                            "with AI. This can take a minute or two..."
                        ):
                            process_document(user, new_document_id)

                        st.success(
                            "AI extraction complete. Open AI Review & "
                            "Approval to verify the extracted details."
                        )

                    except Exception as process_error:

                        st.warning(
                            "The document was uploaded, but AI extraction "
                            f"did not finish: {process_error} "
                            "You can retry from the list below."
                        )

                except Exception as e:

                    st.error(str(e))

    _processing_section(user)

    # ---------------------------------------------
    # RECENT UPLOADS
    # ---------------------------------------------

    st.subheader("Recent Uploads")

    try:

        recent = get_all_documents(user)[:5]

        if recent:

            st.dataframe(
                _documents_table(recent),
                hide_index=True,
                width="stretch"
            )

        else:

            st.info("No documents have been uploaded yet.")

    except Exception as e:

        st.error(f"Unable to load recent uploads: {e}")


def document_list_page(user):

    st.title("Document Library")

    st.caption("Search and manage all uploaded documents")

    try:

        documents = get_all_documents(user)

        if not documents:
            st.info("No documents have been uploaded yet.")
            return

        table_df = _documents_table(documents)

        # ---- Summary cards ----
        total_docs = len(table_df)
        extracted_docs = int(
            table_df["Status"].str.contains("Extracted").sum()
        )

        col1, col2, col3 = st.columns(3)
        col1.metric("Total Documents", total_docs)
        col2.metric("Extracted", extracted_docs)
        col3.metric("Other Statuses", total_docs - extracted_docs)

        # ---- Search and filters ----
        search_col, category_col, status_col = st.columns([2, 1, 1])

        with search_col:
            search_text = st.text_input(
                "Search",
                placeholder="Search by document name or order number...",
                key="library_search"
            ).strip().lower()

        with category_col:
            selected_category = st.selectbox(
                "Category",
                ["All Categories"] + sorted(
                    table_df["Category"].dropna().unique().tolist()
                ),
                key="library_category"
            )

        with status_col:
            selected_status = st.selectbox(
                "Status",
                ["All Statuses"] + sorted(
                    table_df["Status"].dropna().unique().tolist()
                ),
                key="library_status"
            )

        filtered_df = table_df.copy()

        if search_text:
            filtered_df = filtered_df[
                filtered_df["Document"].str.lower().str.contains(
                    search_text, na=False
                )
                | filtered_df["Order No."].astype(str).str.lower().str.contains(
                    search_text, na=False
                )
            ]

        if selected_category != "All Categories":
            filtered_df = filtered_df[
                filtered_df["Category"] == selected_category
            ]

        if selected_status != "All Statuses":
            filtered_df = filtered_df[
                filtered_df["Status"] == selected_status
            ]

        st.caption(
            f"Showing {len(filtered_df)} of {total_docs} documents"
        )

        st.dataframe(
            filtered_df,
            hide_index=True,
            width="stretch"
        )

        st.download_button(
            "Export list (CSV)",
            data=filtered_df.to_csv(index=False).encode("utf-8"),
            file_name="document_library.csv",
            mime="text/csv"
        )

        # ---- View extracted text ----
        st.divider()

        st.subheader("View Extracted Text")

        doc_options = {
            f"{doc['title']} ({doc['order_number'] or 'no order no.'})":
            doc["document_id"]
            for doc in documents
        }

        pick_col, button_col = st.columns([3, 1], vertical_alignment="bottom")

        with pick_col:
            chosen_label = st.selectbox(
                "Select a document",
                list(doc_options.keys()),
                key="library_doc_pick"
            )

        with button_col:
            if st.button("View text", type="primary", width="stretch"):
                st.session_state.selected_document_id = (
                    doc_options[chosen_label]
                )
                st.rerun()

        selected_id = st.session_state.selected_document_id

        if selected_id is not None:

            try:

                result = get_document_extracted_text(user, selected_id)

                with st.container(border=True):

                    st.subheader(result["title"])

                    st.caption(
                        "Processing status: "
                        f"{_status_label(result['processing_status'])}"
                    )

                    st.text_area(
                        "Extracted PDF Text",
                        value=result["extracted_text"],
                        height=400,
                        disabled=True
                    )

                    if st.button("Close extracted text"):
                        st.session_state.selected_document_id = None
                        st.rerun()

            except Exception as e:

                st.error(f"Unable to display extracted text: {e}")

    except Exception as e:

        st.error(f"Unable to load documents: {e}")


# =====================================================
# TASK GENERATION HELPERS (specific districts supported)
# =====================================================

def _match_district_ids(value, district_rows):
    """Work out which districts an order applies to."""

    if value is None or (isinstance(value, (str, list)) and not value):
        raise ValueError(
            "District applicability is missing. In the review form, enter "
            "ALL_DISTRICTS or the district names separated by commas."
        )

    if isinstance(value, list):
        applicability_text = " ".join(str(item) for item in value)
    else:
        applicability_text = str(value)

    lowered = applicability_text.lower()

    # Ignore districts mentioned only to exclude them
    exclusion = re.search(
        r"\b(does not|do not|not apply|not applicable|shall not|"
        r"except|excluding|other than|not for)\b",
        lowered
    )

    if exclusion:
        lowered = lowered[:exclusion.start()]

    if "all_districts" in lowered.replace(" ", "_"):
        return [row["district_id"] for row in district_rows]

    matched = []

    for row in district_rows:
        name = str(row["district_name"]).strip().lower()
        if name and re.search(r"\b" + re.escape(name) + r"\b", lowered):
            matched.append(row["district_id"])

    if not matched:
        raise ValueError(
            f"No district name could be recognised in '{applicability_text}'. "
            "Use ALL_DISTRICTS or exact district names such as Puri."
        )

    return matched


def _resolve_district_ids(reviewed_content):

    with engine.connect() as conn:
        district_rows = conn.execute(
            text("""
                SELECT district_id, district_name
                FROM districts
                ORDER BY district_id
            """)
        ).mappings().all()

    return _match_district_ids(
        reviewed_content.get("district_applicability"),
        [dict(row) for row in district_rows]
    )


def get_approved_extractions_without_tasks(user):

    require_role(user, ["State Administrator"])

    query = text("""
        SELECT
            ed.extraction_id,
            d.title AS document_title,
            d.order_number
        FROM extracted_data ed
        JOIN documents d
            ON ed.document_id = d.document_id
        WHERE ed.review_status = 'APPROVED'
          AND NOT EXISTS (
              SELECT 1
              FROM tasks t
              WHERE t.extraction_id = ed.extraction_id
          )
          AND NOT EXISTS (
              SELECT 1
              FROM tasks t2
              WHERE t2.document_id = ed.document_id
          )
        ORDER BY ed.extraction_id DESC
    """)

    with engine.connect() as conn:
        rows = conn.execute(query).mappings().all()

    return [dict(row) for row in rows]


def _create_assignments_for_districts(user, extraction_id, district_ids):

    with engine.begin() as conn:

        tasks = conn.execute(
            text("""
                SELECT t.task_id, t.due_date, d.department_id
                FROM tasks t
                JOIN documents d ON t.document_id = d.document_id
                WHERE t.extraction_id = :extraction_id
            """),
            {"extraction_id": extraction_id}
        ).mappings().all()

        if not tasks:
            raise ValueError("No tasks found for this extraction.")

        for task in tasks:

            for district_id in district_ids:

                officer = conn.execute(
                    text("""
                        SELECT user_id
                        FROM users
                        WHERE district_id = :district_id
                          AND department_id = :department_id
                          AND role_id = 4
                          AND is_active = 1
                        ORDER BY user_id
                        LIMIT 1
                    """),
                    {
                        "district_id": district_id,
                        "department_id": task["department_id"]
                    }
                ).mappings().first()

                conn.execute(
                    text("""
                        INSERT INTO task_assignments (
                            task_id,
                            district_id,
                            department_id,
                            assigned_user_id,
                            assigned_by,
                            status,
                            due_date
                        )
                        VALUES (
                            :task_id,
                            :district_id,
                            :department_id,
                            :assigned_user_id,
                            :assigned_by,
                            :status,
                            :due_date
                        )
                    """),
                    {
                        "task_id": task["task_id"],
                        "district_id": district_id,
                        "department_id": task["department_id"],
                        "assigned_user_id": (
                            officer["user_id"] if officer else None
                        ),
                        "assigned_by": user["user_id"],
                        "status": "PENDING" if officer else "UNASSIGNED",
                        "due_date": task["due_date"]
                    }
                )


def generate_tasks_and_assignments(user, extraction_id):
    """Create tasks and district assignments for an approved extraction.
    Safe to run again if an earlier attempt stopped half-way.
    Returns (number_of_tasks, number_of_assignments)."""

    require_role(user, ["State Administrator"])

    extraction = get_approved_extraction_for_task_creation(
        user,
        extraction_id
    )

    # Check the districts first, so no tasks are created if this fails
    district_ids = _resolve_district_ids(extraction["reviewed_content"])

    count_tasks = "SELECT COUNT(*) FROM tasks WHERE extraction_id = :e"

    count_assignments = """
        SELECT COUNT(*)
        FROM task_assignments ta
        JOIN tasks t ON ta.task_id = t.task_id
        WHERE t.extraction_id = :e
    """

    with engine.connect() as conn:
        task_count = conn.execute(
            text(count_tasks), {"e": extraction_id}
        ).scalar_one()

    if task_count == 0:
        create_tasks_from_approved_extraction(user, extraction_id)

    with engine.connect() as conn:
        assignment_count = conn.execute(
            text(count_assignments), {"e": extraction_id}
        ).scalar_one()

    if assignment_count == 0:
        _create_assignments_for_districts(user, extraction_id, district_ids)

    with engine.connect() as conn:
        final_tasks = conn.execute(
            text(count_tasks), {"e": extraction_id}
        ).scalar_one()
        final_assignments = conn.execute(
            text(count_assignments), {"e": extraction_id}
        ).scalar_one()

    return final_tasks, final_assignments


def _task_creation_section(user):
    """Approved documents whose tasks have not been created yet."""

    try:
        waiting = get_approved_extractions_without_tasks(user)
    except Exception as error:
        st.error(f"Unable to check approved documents: {error}")
        return

    if not waiting:
        return

    st.divider()

    st.subheader("Approved documents waiting for task creation")

    for record in waiting:

        info_col, button_col = st.columns([3, 1], vertical_alignment="center")

        info_col.write(
            f"**{record['document_title']}** "
            f"({record['order_number'] or 'no order number'})"
        )

        if button_col.button(
            "Create tasks",
            type="primary",
            width="stretch",
            key=f"create_tasks_{record['extraction_id']}"
        ):

            try:

                task_total, assignment_total = generate_tasks_and_assignments(
                    user,
                    record["extraction_id"]
                )

                st.session_state.review_flash = (
                    "success",
                    f"Created {task_total} task(s) and "
                    f"{assignment_total} district assignment(s)."
                )

                st.rerun()

            except Exception as error:

                st.error(str(error))


def ai_review_page(user):

    st.title("AI Review & Approval")

    st.caption("Review and verify extracted information")

    # Message saved before the page reloads (shown once)
    flash = st.session_state.pop("review_flash", None)

    if flash:
        getattr(st, flash[0])(flash[1])

    try:

        pending_records = get_pending_extractions(user)

        if not pending_records:
            st.success(
                "No pending AI extractions. All documents have been reviewed."
            )
            _task_creation_section(user)
            return

        list_col, detail_col = st.columns([1, 2])

        # ---------------------------------------------
        # LEFT: DOCUMENTS WAITING FOR REVIEW
        # ---------------------------------------------

        with list_col:

            st.markdown(
                f"**Waiting for review ({len(pending_records)})**"
            )

            list_df = pd.DataFrame([
                {
                    "ID": record["extraction_id"],
                    "Document": record["original_document_title"],
                    "Status": "🟠 Pending Review"
                }
                for record in pending_records
            ])

            event = st.dataframe(
                list_df,
                hide_index=True,
                width="stretch",
                on_select="rerun",
                selection_mode="single-row",
                key="review_list"
            )

            chosen_rows = event.selection.rows

            row_index = chosen_rows[0] if chosen_rows else 0
            row_index = min(row_index, len(pending_records) - 1)

            selected_id = pending_records[row_index]["extraction_id"]

            st.caption("Click a row to open that document.")

        # ---------------------------------------------
        # RIGHT: EXTRACTED INFORMATION
        # ---------------------------------------------

        with detail_col:

            details = get_extraction_details(user, selected_id)

            ai_data = details["extracted_content"]

            st.subheader(details["original_document_title"])

            st.caption(
                f"Order number: {details['original_order_number']}   |   "
                f"AI model: {details['model_version']}   |   "
                f"Status: {details['review_status']}"
            )

            form_tab, text_tab = st.tabs(
                ["Review & Edit", "Original PDF Text"]
            )

            def to_text(value):

                if value is None:
                    return ""

                if isinstance(value, list):
                    return "\n".join(str(item) for item in value)

                return str(value)

            # ---------- Review and edit ----------
            with form_tab:

                with st.form(key=f"review_form_{selected_id}"):

                    document_title = st.text_input(
                        "Document Title",
                        value=to_text(ai_data.get("document_title"))
                    )

                    name_col, order_col = st.columns(2)

                    department = name_col.text_input(
                        "Department",
                        value=to_text(ai_data.get("department"))
                    )

                    order_number = order_col.text_input(
                        "Order Number",
                        value=to_text(ai_data.get("order_number"))
                    )

                    authority_col, date_col = st.columns(2)

                    issuing_authority = authority_col.text_input(
                        "Issuing Authority",
                        value=to_text(ai_data.get("issuing_authority"))
                    )

                    issue_date = date_col.text_input(
                        "Issue Date",
                        value=to_text(ai_data.get("issue_date"))
                    )

                    deadlines = st.text_area(
                        "Deadline (one per line)",
                        value=to_text(ai_data.get("deadline"))
                    )

                    responsible_authorities = st.text_area(
                        "Responsible Authorities (one per line)",
                        value=to_text(ai_data.get("responsible_authority"))
                    )

                    district_applicability = st.text_area(
                        "District Applicability",
                        help="Type ALL_DISTRICTS, or district names separated "
                             "by commas (for example: Puri).",
                        value=to_text(ai_data.get("district_applicability"))
                    )

                    required_actions = st.text_area(
                        "Required Actions (one per line)",
                        value=to_text(ai_data.get("required_actions")),
                        height=180
                    )

                    save_button = st.form_submit_button(
                        "Save Corrections",
                        width="stretch"
                    )

                if save_button:

                    reviewed_content = ai_data.copy()

                    reviewed_content.update({
                        "document_title": document_title.strip() or None,
                        "department": department.strip() or None,
                        "order_number": order_number.strip() or None,
                        "issuing_authority": issuing_authority.strip() or None,
                        "issue_date": issue_date.strip() or None,
                        "deadline": [
                            item.strip()
                            for item in deadlines.splitlines()
                            if item.strip()
                        ],
                        "responsible_authority": [
                            item.strip()
                            for item in responsible_authorities.splitlines()
                            if item.strip()
                        ],
                        "district_applicability": (
                            district_applicability.strip() or None
                        ),
                        "required_actions": [
                            item.strip()
                            for item in required_actions.splitlines()
                            if item.strip()
                        ]
                    })

                    save_reviewed_extraction(
                        user,
                        selected_id,
                        reviewed_content
                    )

                    st.success("Corrections saved successfully.")

                # ---------- Final decision ----------
                st.info(
                    "Please verify and correct if needed, then save your "
                    "corrections. When you approve, tasks are created "
                    "automatically for the districts listed."
                )

                approve_col, reject_col = st.columns(2)

                with approve_col:

                    if st.button(
                        "Approve Extraction",
                        type="primary",
                        width="stretch",
                        key=f"approve_{selected_id}"
                    ):

                        try:

                            update_extraction_review_status(
                                user,
                                selected_id,
                                "APPROVED"
                            )

                        except Exception as error:

                            st.error(str(error))

                        else:

                            try:

                                task_total, assignment_total = (
                                    generate_tasks_and_assignments(
                                        user,
                                        selected_id
                                    )
                                )

                                st.session_state.review_flash = (
                                    "success",
                                    "Extraction approved. Created "
                                    f"{task_total} task(s) and "
                                    f"{assignment_total} district "
                                    "assignment(s)."
                                )

                            except Exception as error:

                                st.session_state.review_flash = (
                                    "warning",
                                    "Extraction approved, but tasks were "
                                    f"not created: {error} You can create "
                                    "them from the list at the bottom of "
                                    "this page."
                                )

                            st.rerun()

                with reject_col:

                    if st.button(
                        "Reject Extraction",
                        width="stretch",
                        key=f"reject_{selected_id}"
                    ):

                        update_extraction_review_status(
                            user,
                            selected_id,
                            "REJECTED"
                        )

                        st.session_state.review_flash = (
                            "warning",
                            "Extraction rejected."
                        )

                        st.rerun()

            # ---------- Original text ----------
            with text_tab:

                st.text_area(
                    "Original Document Text",
                    value=details["original_document_text"],
                    height=450,
                    disabled=True,
                    key=f"original_text_{selected_id}"
                )

        _task_creation_section(user)

    except Exception as error:

        st.error(f"Unable to load AI review page: {error}")


# =====================================================
# DISTRICT-LEVEL DASHBOARDS (Officer and Administrator)
# =====================================================

def _mark_new_evidence_as_submitted():
    """Evidence uploaded with a progress update is saved without a review
    status. Mark it as SUBMITTED so the District Administrator can review it."""

    try:
        with engine.begin() as conn:
            conn.execute(
                text("""
                    UPDATE task_updates
                    SET evidence_status = 'SUBMITTED'
                    WHERE evidence_path IS NOT NULL
                      AND evidence_status IS NULL
                """)
            )
    except Exception:
        pass


def _evidence_label(status):
    """Readable evidence review status with a coloured dot."""

    labels = {
        "SUBMITTED": "🟠 Waiting for review",
        "APPROVED": "🟢 Approved",
        "REJECTED": "🔴 Rejected"
    }

    return labels.get(status or "SUBMITTED", str(status))


def _is_task_locked(assignment_id):
    """A task is locked once it is COMPLETED and its latest evidence
    has been APPROVED by the District Administrator."""

    with engine.connect() as conn:
        row = conn.execute(
            text("""
                SELECT ta.status, tu.evidence_status
                FROM task_assignments ta
                LEFT JOIN task_updates tu
                    ON tu.assignment_id = ta.assignment_id
                   AND tu.update_id = (
                       SELECT MAX(update_id)
                       FROM task_updates
                       WHERE assignment_id = ta.assignment_id
                         AND evidence_path IS NOT NULL
                   )
                WHERE ta.assignment_id = :a
            """),
            {"a": assignment_id}
        ).mappings().first()

    return bool(
        row
        and row["status"] == "COMPLETED"
        and row["evidence_status"] == "APPROVED"
    )


def _evidence_download_button(record, key):
    """Download button for an evidence file."""

    evidence_file = Path(__file__).resolve().parent / record["evidence_path"]

    if evidence_file.exists():

        with open(evidence_file, "rb") as file:
            st.download_button(
                label="Download Evidence",
                data=file.read(),
                file_name=evidence_file.name,
                key=key,
                width="stretch"
            )

    else:

        st.warning("Evidence file could not be found.")


def district_department_officer_dashboard(user):

    _mark_new_evidence_as_submitted()

    flash = st.session_state.pop("officer_flash", None)

    if flash:
        getattr(st, flash[0])(flash[1])

    try:
        assignments = get_officer_assignments(user)
        evidence_records = get_task_evidence(user)
    except Exception as error:
        st.error(f"Unable to load your tasks: {error}")
        return

    # Latest evidence record for each task
    latest_records = {}

    for record in evidence_records:
        task_key = record["assignment_id"]
        if (
            task_key not in latest_records
            or record["update_id"] > latest_records[task_key]["update_id"]
        ):
            latest_records[task_key] = record

    rejected_count = sum(
        1 for record in latest_records.values()
        if (record["evidence_status"] or "SUBMITTED") == "REJECTED"
    )

    def count_status(name):
        return sum(1 for a in assignments if a["assignment_status"] == name)

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Assigned Tasks", len(assignments))
    col2.metric("Pending", count_status("PENDING"))
    col3.metric("In Progress", count_status("IN_PROGRESS"))
    col4.metric("Completed", count_status("COMPLETED"))

    if rejected_count:
        st.error(
            f"{rejected_count} evidence file(s) were rejected. Open the "
            "Submitted Evidence tab to correct and resubmit."
        )

    tasks_tab, evidence_tab = st.tabs(["My Tasks", "Submitted Evidence"])

    # ---------------------------------------------
    # MY TASKS
    # ---------------------------------------------

    with tasks_tab:

        if not assignments:

            st.info("No tasks have been assigned to you yet.")

        else:

            search_col, status_col = st.columns([2, 1])

            search_text = search_col.text_input(
                "Search",
                placeholder="Search by task or government order...",
                key="officer_task_search"
            ).strip().lower()

            selected_status = status_col.selectbox(
                "Status",
                ["All Statuses", "PENDING", "IN_PROGRESS", "COMPLETED"],
                format_func=lambda s: s.replace("_", " ").title(),
                key="officer_task_status"
            )

            filtered = [
                a for a in assignments
                if (
                    not search_text
                    or search_text in str(a["action_description"]).lower()
                    or search_text in str(a["document_title"]).lower()
                )
                and (
                    selected_status == "All Statuses"
                    or a["assignment_status"] == selected_status
                )
            ]

            if not filtered:

                st.info("No tasks match your filters.")

            else:

                task_df = pd.DataFrame([
                    {
                        "Task": a["action_description"],
                        "Government Order": a["document_title"],
                        "Due Date": a["due_date"] or "Not specified",
                        "Status": _status_label(a["assignment_status"])
                    }
                    for a in filtered
                ])

                event = st.dataframe(
                    task_df,
                    hide_index=True,
                    width="stretch",
                    on_select="rerun",
                    selection_mode="single-row",
                    key="officer_tasks_table"
                )

                chosen = event.selection.rows

                if not chosen:

                    st.caption("Click a task to update its progress.")

                else:

                    task = filtered[min(chosen[0], len(filtered) - 1)]

                    with st.container(border=True):

                        st.subheader("Update Task Progress")

                        st.write("**Task:**", task["action_description"])

                        info1, info2, info3 = st.columns(3)

                        info1.write(
                            "**Order No.:** " + str(task["order_number"])
                        )
                        info2.write(
                            "**Due Date:** "
                            + str(task["due_date"] or "Not specified")
                        )
                        info3.write(
                            "**Current Status:** "
                            + _status_label(task["assignment_status"])
                        )

                        if _is_task_locked(task["assignment_id"]):

                            st.success(
                                "This task is completed and its evidence "
                                "has been approved by the District "
                                "Administrator. It is locked and cannot "
                                "be changed."
                            )

                        else:

                            status_options = ["PENDING", "IN_PROGRESS", "COMPLETED"]

                            current_index = (
                                status_options.index(task["assignment_status"])
                                if task["assignment_status"] in status_options
                                else 0
                            )

                            with st.form(
                                key=f"progress_form_{task['assignment_id']}"
                            ):

                                new_status = st.selectbox(
                                    "Update Status",
                                    options=status_options,
                                    index=current_index,
                                    format_func=lambda s: s.replace("_", " ").title()
                                )

                                remarks = st.text_area(
                                    "Progress Remarks",
                                    placeholder=(
                                        "Describe the work completed "
                                        "or progress made..."
                                    )
                                )

                                uploaded_evidence = st.file_uploader(
                                    "Attach Evidence (Optional)",
                                    type=["pdf", "docx", "jpg", "jpeg", "png"],
                                    key=f"evidence_{task['assignment_id']}"
                                )

                                submit_update = st.form_submit_button(
                                    "Submit Progress",
                                    type="primary",
                                    width="stretch"
                                )

                                if submit_update:

                                    try:

                                        evidence_path = None

                                        if uploaded_evidence is not None:
                                            evidence_path = upload_task_evidence(
                                                user,
                                                task["assignment_id"],
                                                uploaded_evidence
                                            )

                                        result = update_assignment_progress(
                                            user=user,
                                            assignment_id=task["assignment_id"],
                                            new_status=new_status,
                                            remarks=remarks,
                                            evidence_path=evidence_path
                                        )

                                        _mark_new_evidence_as_submitted()

                                        st.session_state.officer_flash = (
                                            "success",
                                            result
                                        )

                                        st.rerun()

                                    except Exception as error:

                                        st.error(str(error))

    # ---------------------------------------------
    # SUBMITTED EVIDENCE
    # ---------------------------------------------

    with evidence_tab:

        if not evidence_records:

            st.info("No evidence has been submitted yet.")

        else:

            records = sorted(
                evidence_records,
                key=lambda r: r["update_id"],
                reverse=True
            )

            evidence_df = pd.DataFrame([
                {
                    "Task": r["action_description"],
                    "Progress": str(r["new_status"]).replace("_", " ").title(),
                    "Review Status": _evidence_label(r["evidence_status"]),
                    "Review Remarks": r["review_remarks"] or "-"
                }
                for r in records
            ])

            event = st.dataframe(
                evidence_df,
                hide_index=True,
                width="stretch",
                on_select="rerun",
                selection_mode="single-row",
                key="officer_evidence_table"
            )

            chosen = event.selection.rows

            if not chosen:

                st.caption("Click a row to see details.")

            else:

                record = records[min(chosen[0], len(records) - 1)]

                status = record["evidence_status"] or "SUBMITTED"

                with st.container(border=True):

                    st.subheader("Evidence Details")

                    st.write("**Task:**", record["action_description"])
                    st.write("**Government Order:**", record["document_title"])
                    st.write(
                        "**Your Remarks:**",
                        record["remarks"] or "No remarks"
                    )
                    st.write("**Review Status:**", _evidence_label(status))

                    if status == "REJECTED":

                        st.error(
                            "Rejected by the District Administrator: "
                            + (record["review_remarks"] or "No remarks provided.")
                        )

                    elif status == "APPROVED":

                        st.success(
                            "Approved by the District Administrator."
                        )

                    else:

                        st.info("Waiting for administrator review.")

                    if record["reviewed_at"]:
                        st.caption(f"Reviewed at: {record['reviewed_at']}")

                    _evidence_download_button(
                        record,
                        f"download_evidence_{record['update_id']}"
                    )

                    latest_record = latest_records[record["assignment_id"]]

                    if (
                        record["update_id"] == latest_record["update_id"]
                        and status == "REJECTED"
                    ):

                        st.warning(
                            "Please correct the issues mentioned by the "
                            "District Administrator."
                        )

                        with st.form(
                            key=f"resubmit_evidence_{record['assignment_id']}"
                        ):

                            st.write("**Upload Corrected Evidence**")

                            corrected_file = st.file_uploader(
                                "Select corrected evidence",
                                type=["pdf", "docx", "jpg", "jpeg", "png"],
                                key=f"corrected_file_{record['assignment_id']}"
                            )

                            resubmission_remarks = st.text_area(
                                "Resubmission Remarks",
                                placeholder=(
                                    "Explain what corrections you have made..."
                                ),
                                key=f"resubmission_remarks_{record['assignment_id']}"
                            )

                            submit_correction = st.form_submit_button(
                                "Resubmit Evidence",
                                type="primary",
                                width="stretch"
                            )

                            if submit_correction:

                                if not corrected_file:

                                    st.error(
                                        "Please select a corrected evidence file."
                                    )

                                elif not resubmission_remarks.strip():

                                    st.error(
                                        "Please provide resubmission remarks."
                                    )

                                else:

                                    try:

                                        message = resubmit_task_evidence(
                                            user=user,
                                            assignment_id=record["assignment_id"],
                                            uploaded_file=corrected_file,
                                            remarks=resubmission_remarks
                                        )

                                        st.session_state.officer_flash = (
                                            "success",
                                            message
                                        )

                                        st.rerun()

                                    except Exception as error:

                                        st.error(
                                            f"Evidence resubmission failed: {error}"
                                        )


def district_administrator_dashboard(user):

    _mark_new_evidence_as_submitted()

    flash = st.session_state.pop("admin_flash", None)

    if flash:
        getattr(st, flash[0])(flash[1])

    try:
        summary = get_district_task_monitoring_summary(user)
        assignments = get_district_assignments(user)
        evidence_records = get_task_evidence(user)
    except Exception as error:
        st.error(f"Unable to load district information: {error}")
        return

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Tasks", summary["total_tasks"])
    col2.metric("Total Assignments", summary["total_assignments"])
    col3.metric("In Progress", summary["in_progress_assignments"])
    col4.metric("Completed", summary["completed_assignments"])

    col5, col6, col7 = st.columns(3)

    col5.metric("Pending", summary["pending_assignments"])
    col6.metric("Unassigned", summary["unassigned_assignments"])
    col7.metric("Overdue", summary["overdue_assignments"])

    waiting = sum(
        1 for r in evidence_records
        if (r["evidence_status"] or "SUBMITTED") == "SUBMITTED"
    )

    if waiting:
        st.warning(
            f"{waiting} evidence file(s) are waiting for your review."
        )

    evidence_tab, assignments_tab = st.tabs(
        ["Evidence Verification", "District Assignments"]
    )

    # ---------------------------------------------
    # EVIDENCE VERIFICATION
    # ---------------------------------------------

    with evidence_tab:

        if not evidence_records:

            st.info("No evidence has been submitted yet.")

        else:

            filter_options = {
                "Waiting for review": "SUBMITTED",
                "Approved": "APPROVED",
                "Rejected": "REJECTED",
                "All": None
            }

            chosen_filter = st.selectbox(
                "Show",
                list(filter_options.keys()),
                key="admin_evidence_filter"
            )

            wanted = filter_options[chosen_filter]

            records = sorted(
                [
                    r for r in evidence_records
                    if wanted is None
                    or (r["evidence_status"] or "SUBMITTED") == wanted
                ],
                key=lambda r: r["update_id"],
                reverse=True
            )

            if not records:

                st.info("No evidence in this list.")

            else:

                list_col, detail_col = st.columns([1, 1.4])

                with list_col:

                    evidence_df = pd.DataFrame([
                        {
                            "Task": r["action_description"],
                            "Officer": r["uploaded_by"],
                            "Status": _evidence_label(r["evidence_status"])
                        }
                        for r in records
                    ])

                    event = st.dataframe(
                        evidence_df,
                        hide_index=True,
                        width="stretch",
                        on_select="rerun",
                        selection_mode="single-row",
                        key=f"admin_evidence_table_{chosen_filter}"
                    )

                    st.caption("Click a row to open it.")

                chosen = event.selection.rows

                record = records[
                    min(chosen[0] if chosen else 0, len(records) - 1)
                ]

                status = record["evidence_status"] or "SUBMITTED"

                with detail_col:

                    with st.container(border=True):

                        st.subheader("Evidence Details")

                        st.write("**Task:**", record["action_description"])
                        st.write(
                            "**Government Order:**",
                            record["document_title"]
                        )
                        st.write("**Uploaded By:**", record["uploaded_by"])
                        st.write(
                            "**Officer Remarks:**",
                            record["remarks"] or "No remarks"
                        )
                        st.write("**Status:**", _evidence_label(status))

                        _evidence_download_button(
                            record,
                            f"admin_evidence_{record['update_id']}"
                        )

                        if status == "SUBMITTED":

                            with st.form(
                                key=f"review_form_{record['update_id']}"
                            ):

                                review_remarks = st.text_area(
                                    "Review Remarks",
                                    placeholder=(
                                        "Required if you reject the evidence"
                                    )
                                )

                                approve_col, reject_col = st.columns(2)

                                approve = approve_col.form_submit_button(
                                    "Approve Evidence",
                                    type="primary",
                                    width="stretch"
                                )

                                reject = reject_col.form_submit_button(
                                    "Reject Evidence",
                                    width="stretch"
                                )

                                if approve or reject:

                                    if reject and not review_remarks.strip():

                                        st.error(
                                            "Please provide remarks before "
                                            "rejecting evidence."
                                        )

                                    else:

                                        success, message = review_task_evidence(
                                            user=user,
                                            update_id=record["update_id"],
                                            decision=(
                                                "APPROVED" if approve
                                                else "REJECTED"
                                            ),
                                            review_remarks=review_remarks.strip()
                                        )

                                        if success:

                                            st.session_state.admin_flash = (
                                                "success",
                                                message
                                            )

                                            st.rerun()

                                        else:

                                            st.error(message)

                        else:

                            st.write(
                                "**Review Remarks:**",
                                record["review_remarks"] or "No review remarks"
                            )

                            st.write(
                                "**Reviewed At:**",
                                record["reviewed_at"] or "Not reviewed"
                            )

    # ---------------------------------------------
    # DISTRICT ASSIGNMENTS
    # ---------------------------------------------

    with assignments_tab:

        if not assignments:

            st.info("No assignments found for your district.")

        else:

            status_filter = st.selectbox(
                "Status",
                ["All Statuses", "UNASSIGNED", "PENDING",
                 "IN_PROGRESS", "COMPLETED"],
                format_func=lambda s: s.replace("_", " ").title(),
                key="admin_assignment_status"
            )

            shown = [
                a for a in assignments
                if status_filter == "All Statuses"
                or a["status"] == status_filter
            ]

            st.caption(
                f"Showing {len(shown)} of {len(assignments)} assignments"
            )

            if shown:

                st.dataframe(
                    pd.DataFrame([
                        {
                            "Task": a["action_description"],
                            "Government Order": a["document_title"],
                            "Officer": a["assigned_officer"] or "Not assigned",
                            "Due Date": a["due_date"] or "Not specified",
                            "Status": _status_label(a["status"])
                        }
                        for a in shown
                    ]),
                    hide_index=True,
                    width="stretch"
                )


def assignment_management_page(user):

    st.title("Task Assignments")

    st.caption(
        "Monitor district-wise task distribution and assign tasks "
        "to eligible officers"
    )

    try:

        assignments = get_all_task_assignments(user)

        if not assignments:
            st.info("No task assignments found.")
            return

        # ---------------------------------------------
        # SUMMARY CARDS
        # ---------------------------------------------

        total = len(assignments)

        def count_status(name):
            return sum(1 for a in assignments if a["status"] == name)

        col1, col2, col3, col4, col5 = st.columns(5)

        col1.metric("Total Assignments", total)
        col2.metric("Unassigned", count_status("UNASSIGNED"))
        col3.metric("Pending", count_status("PENDING"))
        col4.metric("In Progress", count_status("IN_PROGRESS"))
        col5.metric("Completed", count_status("COMPLETED"))

        # ---------------------------------------------
        # SEARCH AND FILTERS
        # ---------------------------------------------

        search_col, district_col, status_col = st.columns([2, 1, 1])

        search_text = search_col.text_input(
            "Search",
            placeholder="Search by task or government order..."
        ).strip().lower()

        districts = sorted(set(
            a["district_name"] for a in assignments
            if a.get("district_name")
        ))

        selected_district = district_col.selectbox(
            "District",
            ["All Districts"] + districts
        )

        selected_status = status_col.selectbox(
            "Status",
            ["All Statuses", "UNASSIGNED", "PENDING",
             "IN_PROGRESS", "COMPLETED"],
            format_func=lambda s: s.replace("_", " ").title()
        )

        filtered = assignments.copy()

        if search_text:
            filtered = [
                a for a in filtered
                if search_text in str(a.get("action_description", "")).lower()
                or search_text in str(a.get("document_title", "")).lower()
            ]

        if selected_district != "All Districts":
            filtered = [
                a for a in filtered
                if a.get("district_name") == selected_district
            ]

        if selected_status != "All Statuses":
            filtered = [
                a for a in filtered
                if a.get("status") == selected_status
            ]

        if not filtered:
            st.info("No assignments match your filters.")
            return

        # ---------------------------------------------
        # TABLE (click a row to open it)
        # ---------------------------------------------

        page_size = 10

        total_pages = (len(filtered) + page_size - 1) // page_size

        info_col, page_col = st.columns([3, 1])

        info_col.caption(
            f"Showing {len(filtered)} of {total} assignments"
        )

        current_page = page_col.selectbox(
            "Page",
            options=list(range(1, total_pages + 1)),
            format_func=lambda p: f"Page {p} of {total_pages}",
            key="assignment_table_page",
            label_visibility="collapsed"
        )

        start_index = (current_page - 1) * page_size

        page_records = filtered[start_index:start_index + page_size]

        assignment_df = pd.DataFrame([
            {
                "Task": a["action_description"],
                "District": a["district_name"],
                "Department": a["department_name"],
                "Due Date": a["due_date"] or "Not specified",
                "Officer": a.get("assigned_officer") or "Not assigned",
                "Status": _status_label(a["status"])
            }
            for a in page_records
        ])

        event = st.dataframe(
            assignment_df,
            hide_index=True,
            width="stretch",
            on_select="rerun",
            selection_mode="single-row",
            key=f"assignment_table_{current_page}"
        )

        chosen_rows = event.selection.rows

        if not chosen_rows:
            st.caption("Click a row to see details and assign an officer.")
            return

        assignment = page_records[min(chosen_rows[0], len(page_records) - 1)]

        # ---------------------------------------------
        # DETAILS AND OFFICER ASSIGNMENT
        # ---------------------------------------------

        with st.container(border=True):

            st.subheader("Assignment Details")

            col1, col2 = st.columns(2)

            with col1:
                st.write("**Task:**", assignment["action_description"])
                st.write("**District:**", assignment["district_name"])
                st.write("**Department:**", assignment["department_name"])

            with col2:
                st.write("**Government Order:**", assignment["document_title"])
                st.write(
                    "**Due Date:**",
                    assignment["due_date"] or "Not specified"
                )
                st.write("**Status:**", _status_label(assignment["status"]))

            st.write(
                "**Assigned Officer:**",
                assignment.get("assigned_officer") or "Not assigned"
            )

            if assignment["status"] == "UNASSIGNED":

                eligible_officers = get_eligible_officers_for_assignment(
                    user,
                    assignment["assignment_id"]
                )

                if eligible_officers:

                    officer_options = {
                        officer["full_name"]: officer["user_id"]
                        for officer in eligible_officers
                    }

                    selected_officer = st.selectbox(
                        "Choose District Department Officer",
                        options=list(officer_options.keys()),
                        key=f"officer_select_{assignment['assignment_id']}"
                    )

                    if st.button(
                        "Assign Officer",
                        type="primary",
                        key=f"assign_{assignment['assignment_id']}"
                    ):

                        result = assign_task_to_officer(
                            user,
                            assignment["assignment_id"],
                            officer_options[selected_officer]
                        )

                        st.success(result)

                        st.rerun()

                else:

                    st.warning(
                        "No active District Department Officer is available "
                        "for this district and department."
                    )

            else:

                st.info("This assignment has already been allocated.")

    except Exception as e:

        st.error(f"Unable to load assignment management page: {e}")


def show_dashboard(user):

    role = user["role_name"]

    if role not in (
        "State Administrator",
        "District Department Officer",
        "District Administrator"
    ):

        st.subheader(f"Welcome, {user['full_name']}")
        st.write(f"**Role:** {role}")
        st.write(f"**Email:** {user['email']}")

        st.divider()

    # ---------------------------------------------
    # STATE ADMINISTRATOR
    # ---------------------------------------------

    
    # ---------------------------------------------
    # STATE ADMINISTRATOR DASHBOARD
    # ---------------------------------------------

    if role == "State Administrator":

        st.title(f"Welcome, {user['full_name']}")

        st.caption("Government Order Management Dashboard")

        # -----------------------------------------
        # LOAD TASK MONITORING DATA
        # -----------------------------------------

        try:

            summary = get_task_monitoring_summary(user)

            # -------------------------------------
            # OVERVIEW METRICS
            # -------------------------------------

            col1, col2, col3, col4 = st.columns(4)

            col1.metric("Total Tasks", summary["total_tasks"])
            col2.metric("Total Assignments", summary["total_assignments"])
            col3.metric("In Progress", summary["in_progress_assignments"])
            col4.metric("Completed", summary["completed_assignments"])

            col1, col2, col3 = st.columns(3)

            col1.metric("Pending", summary["pending_assignments"])
            col2.metric(
                "Awaiting Assignment",
                summary["unassigned_assignments"]
            )
            col3.metric("Overdue", summary["overdue_assignments"])

            if summary["unassigned_assignments"] > 0:

                st.info(
                    f"{summary['unassigned_assignments']} assignments "
                    "are awaiting allocation to eligible officers."
                )

            if summary["overdue_assignments"] > 0:

                st.warning(
                    f"{summary['overdue_assignments']} assignments "
                    "have passed their deadlines."
                )

        except Exception as e:

            st.error(
                f"Unable to load task monitoring summary: {e}"
            )

        # -----------------------------------------
        # DASHBOARD TABS
        # -----------------------------------------

        overview_tab, evidence_tab = st.tabs(
            ["Task Overview", "Evidence Monitoring"]
        )

        # -----------------------------------------
        # TASK OVERVIEW
        # -----------------------------------------

        with overview_tab:

            import altair as alt

            status_colors = {
                "Completed": "#1E9E5A",
                "In Progress": "#1F6FEB",
                "Pending": "#F2A33A"
            }

            left, right = st.columns([1, 1.6])

            # ---- Implementation overview (donut) ----
            with left:

                st.markdown("**Implementation Overview**")

                counts = {
                    "Completed": summary["completed_assignments"],
                    "In Progress": summary["in_progress_assignments"],
                    "Pending": summary["pending_assignments"]
                }

                total_counted = sum(counts.values())

                if total_counted == 0:

                    st.info("No task progress to show yet.")

                else:

                    donut_df = pd.DataFrame({
                        "Status": list(counts.keys()),
                        "Count": list(counts.values())
                    })

                    donut = alt.Chart(donut_df).mark_arc(
                        innerRadius=70
                    ).encode(
                        theta="Count:Q",
                        color=alt.Color(
                            "Status:N",
                            scale=alt.Scale(
                                domain=list(status_colors.keys()),
                                range=list(status_colors.values())
                            ),
                            legend=alt.Legend(title=None, orient="bottom")
                        ),
                        tooltip=["Status", "Count"]
                    )

                    percent_done = round(
                        counts["Completed"] * 100 / total_counted
                    )

                    centre_text = alt.Chart(
                        pd.DataFrame({"t": [f"{percent_done}%"]})
                    ).mark_text(
                        size=28, fontWeight="bold", color="#0F1B33"
                    ).encode(text="t:N")

                    st.altair_chart(
                        alt.layer(donut, centre_text).properties(height=280),
                        width="stretch"
                    )

                    st.caption("Share of assignments completed")

            # ---- District-wise progress (stacked bars) ----
            with right:

                st.markdown("**District-wise Progress**")

                try:

                    assignment_rows = get_all_task_assignments(user)

                    status_labels = {
                        "COMPLETED": "Completed",
                        "IN_PROGRESS": "In Progress",
                        "PENDING": "Pending"
                    }

                    rows = []

                    for r in assignment_rows:

                        label = status_labels.get(
                            str(r.get("status") or "").upper()
                        )

                        if label:
                            rows.append({
                                "District": r["district_name"],
                                "Status": label
                            })

                    if rows:

                        district_df = (
                            pd.DataFrame(rows)
                            .groupby(["District", "Status"])
                            .size()
                            .reset_index(name="Count")
                        )

                        n_districts = district_df["District"].nunique()

                        bars = alt.Chart(district_df).mark_bar().encode(
                            y=alt.Y("District:N", title=None, sort="-x"),
                            x=alt.X("Count:Q", title="Assignments"),
                            color=alt.Color(
                                "Status:N",
                                scale=alt.Scale(
                                    domain=list(status_colors.keys()),
                                    range=list(status_colors.values())
                                ),
                                legend=alt.Legend(title=None, orient="top")
                            ),
                            tooltip=["District", "Status", "Count"]
                        ).properties(
                            height=max(280, n_districts * 22)
                        )

                        st.altair_chart(bars, width="stretch")

                    else:

                        st.info("No district assignments to show yet.")

                except Exception as e:

                    st.error(f"Unable to load district-wise progress: {e}")

        # -----------------------------------------
        # EVIDENCE MONITORING
        # -----------------------------------------

        with evidence_tab:

            st.subheader("State-wide Evidence Monitoring")

            try:

                evidence_records = get_task_evidence(user)

                total_evidence = len(evidence_records)

                pending_evidence = sum(
                    1 for r in evidence_records
                    if (r.get("evidence_status") or "SUBMITTED") == "SUBMITTED"
                )

                approved_evidence = sum(
                    1 for r in evidence_records
                    if r.get("evidence_status") == "APPROVED"
                )

                rejected_evidence = sum(
                    1 for r in evidence_records
                    if r.get("evidence_status") == "REJECTED"
                )

                col1, col2, col3, col4 = st.columns(4)

                col1.metric("Total Evidence", total_evidence)
                col2.metric("Pending Review", pending_evidence)
                col3.metric("Approved", approved_evidence)
                col4.metric("Rejected", rejected_evidence)

                # District-wise summary

                district_summary = {}

                for record in evidence_records:

                    district_id = record["district_id"]

                    if district_id not in district_summary:

                        district_summary[district_id] = {
                            "District ID": district_id,
                            "Total": 0,
                            "Pending": 0,
                            "Approved": 0,
                            "Rejected": 0
                        }

                    district_summary[district_id]["Total"] += 1

                    status = (
                        record.get("evidence_status") or "SUBMITTED"
                    )

                    if status == "SUBMITTED":
                        district_summary[district_id]["Pending"] += 1

                    elif status == "APPROVED":
                        district_summary[district_id]["Approved"] += 1

                    elif status == "REJECTED":
                        district_summary[district_id]["Rejected"] += 1

                st.write("**District-wise Evidence Summary**")

                if district_summary:

                    district_df = pd.DataFrame(
                        list(district_summary.values())
                    )

                    st.dataframe(
                        district_df,
                        hide_index=True,
                        width="stretch",
                        height=220
                    )

                else:

                    st.info("No evidence records available.")

                # Evidence details

                st.write("**Evidence Submission Details**")

                if evidence_records:

                    evidence_df = pd.DataFrame([
                        {
                            "Task": r.get("action_description"),
                            "Government Order": r.get("document_title"),
                            "District ID": r.get("district_id"),
                            "Uploaded By": r.get("uploaded_by"),
                            "Progress": r.get("new_status"),
                            "Evidence Status": (
                                r.get("evidence_status") or "SUBMITTED"
                            )
                        }
                        for r in evidence_records
                    ])

                    st.dataframe(
                        evidence_df,
                        hide_index=True,
                        width="stretch",
                        height=300
                    )

                else:

                    st.info("No evidence has been submitted yet.")

            except Exception as e:

                st.error(
                    f"Unable to load evidence monitoring: {e}"
                )

    # ---------------------------------------------
    # DISTRICT DEPARTMENT OFFICER
    # ---------------------------------------------

    elif role == "District Department Officer":

        st.title(f"Welcome, {user['full_name']}")

        st.caption(
            "Update progress on your assigned tasks and submit evidence."
        )

        district_department_officer_dashboard(user)

    # ---------------------------------------------
    # DISTRICT ADMINISTRATOR
    # ---------------------------------------------

    elif role == "District Administrator":

        st.title(f"Welcome, {user['full_name']}")

        st.caption(
            "Monitor government order implementation and verify evidence "
            "in your district."
        )

        district_administrator_dashboard(user)

    # ---------------------------------------------
    # FIELD OFFICER
    # ---------------------------------------------

    elif role == "Field Officer":

        st.header("Field Officer Dashboard")

        st.write(
            "View assigned tasks and submit progress updates."
        )

    else:

        st.error("Unknown user role.")


# =====================================================
# LOGGED-IN APPLICATION
# =====================================================

if st.session_state.user is not None:

    user = st.session_state.user


    # ---------------------------------------------
    # STATE ADMINISTRATOR SIDEBAR NAVIGATION
    # ---------------------------------------------

    if user["role_name"] == "State Administrator":

        with st.sidebar:

            sidebar_brand("State Administrator")

            nav_items = [
                "Dashboard",
                "User Management",
                "Upload Documents",
                "Document Library",
                "AI Review & Approval",
                "Task Assignments"
            ]

            if "nav_page" not in st.session_state:
                st.session_state.nav_page = "Dashboard"

            for nav_number, nav_name in enumerate(nav_items):

                if st.button(
                    nav_name,
                    key=f"nav_{nav_number}",
                    type=(
                        "primary"
                        if st.session_state.nav_page == nav_name
                        else "secondary"
                    ),
                    width="stretch"
                ):
                    st.session_state.nav_page = nav_name
                    st.rerun()

            selected_page = st.session_state.nav_page

            st.divider()

            if st.button("Logout", key="sidebar_logout", width="stretch"):

                st.session_state.user = None
                st.session_state.show_user_management = False
                st.session_state.show_document_upload = False
                st.session_state.show_document_list = False
                st.session_state.show_ai_review = False
                st.session_state.show_assignment_management = False

                st.rerun()

        st.session_state.show_user_management = (
            selected_page == "User Management"
        )

        st.session_state.show_document_upload = (
            selected_page == "Upload Documents"
        )

        st.session_state.show_document_list = (
            selected_page == "Document Library"
        )

        st.session_state.show_ai_review = (
            selected_page == "AI Review & Approval"
        )

        st.session_state.show_assignment_management = (
            selected_page == "Task Assignments"
        )



    # ---------------------------------------------
    # USER MANAGEMENT PAGE
    # ---------------------------------------------

    if (
        user["role_name"] == "State Administrator"
        and st.session_state.show_user_management
    ):

        user_management_page(user)

    # ---------------------------------------------
    # DOCUMENT UPLOAD PAGE
    # ---------------------------------------------

    elif (
        user["role_name"] == "State Administrator"
        and st.session_state.show_document_upload
    ):

        document_upload_page(user)

    # ---------------------------------------------
    # DOCUMENT LIST PAGE
    # ---------------------------------------------

    elif (
        user["role_name"] == "State Administrator"
        and st.session_state.show_document_list
    ):

        document_list_page(user)

    # ---------------------------------------------
    # AI REVIEW PAGE
    # ---------------------------------------------

    elif (
        user["role_name"] == "State Administrator"
        and st.session_state.show_ai_review
    ):

        ai_review_page(user)

    # ---------------------------------------------
    # ASSIGNMENT MANAGEMENT PAGE
    # ---------------------------------------------

    elif (
        user["role_name"] == "State Administrator"
        and st.session_state.show_assignment_management
    ):

        assignment_management_page(user)

    # ---------------------------------------------
    # ROLE DASHBOARD
    # ---------------------------------------------

    else:

        show_dashboard(user)

    if user["role_name"] != "State Administrator":

        st.divider()

        # ---------------------------------------------
        # LOGOUT
        # ---------------------------------------------

        if st.button("Logout"):

            st.session_state.user = None
            st.session_state.show_user_management = False
            st.session_state.show_document_upload = False
            st.session_state.show_document_list = False
            st.session_state.show_ai_review = False
            st.session_state.show_assignment_management = False

            st.rerun()


# =====================================================
# LOGIN PAGE
# =====================================================

else:

    _left, _centre, _right = st.columns([1, 1.1, 1])

    with _centre:

        login_hero()

        with st.form("login_form"):

            email = st.text_input("Email Address")

            password = st.text_input(
                "Password",
                type="password"
            )

            login_button = st.form_submit_button(
                "Login",
                type="primary",
                width="stretch"
            )

            if login_button:

                try:

                    user = authenticate_user(email, password)

                    if user:

                        st.session_state.user = user
                        st.session_state.show_user_management = False
                        st.session_state.show_document_upload = False
                        st.session_state.show_document_list = False
                        st.session_state.show_ai_review = False
                        st.session_state.show_assignment_management = False

                        st.rerun()

                    else:

                        st.error(
                            "Invalid email or password, "
                            "or your account is inactive."
                        )

                except Exception as e:

                    st.error(f"Login failed: {e}")