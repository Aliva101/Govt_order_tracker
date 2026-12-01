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
    review_task_evidence,
    resubmit_task_evidence,
    get_approved_extraction_for_task_creation,
    create_tasks_from_approved_extraction
)
from modules.authorization import require_role
import re
import html as _html
from datetime import datetime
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

/* ---------- KPI cards ---------- */
.kpi {{ display:flex; justify-content:space-between; align-items:flex-start; gap:.6rem;
    background:#FFFFFF; border:1px solid {BORDER}; border-left:4px solid {BLUE};
    border-radius:12px; padding:.85rem 1rem; box-shadow:0 1px 3px rgba(11,42,91,.05); min-height:92px; }}
.kpi .label {{ font-size:.78rem; color:{MUTED}; margin-bottom:.1rem; }}
.kpi .value {{ font-size:1.7rem; font-weight:700; color:{TEXT}; line-height:1.15; }}
.kpi .sub {{ font-size:.74rem; color:{MUTED}; margin-top:.15rem; }}
.kpi .icon {{ width:40px; height:40px; border-radius:10px; display:flex; align-items:center;
    justify-content:center; font-size:1.15rem; flex:none; background:#E6F0FF; }}
.kpi.tone-green {{ border-left-color:#1E9E5A; }} .kpi.tone-green .icon {{ background:#E3F6EA; }}
.kpi.tone-orange {{ border-left-color:#F2A33A; }} .kpi.tone-orange .icon {{ background:#FFF0DC; }}
.kpi.tone-red {{ border-left-color:#DC2626; }} .kpi.tone-red .icon {{ background:#FDE7E7; }}
.kpi.tone-purple {{ border-left-color:#7C4DDB; }} .kpi.tone-purple .icon {{ background:#EFE8FB; }}
.kpi.tone-grey {{ border-left-color:#9AA5B8; }} .kpi.tone-grey .icon {{ background:#EEF1F5; }}

/* ---------- Pills ---------- */
.pill {{ display:inline-block; padding:.12rem .65rem; border-radius:999px; font-size:.74rem;
    font-weight:600; white-space:nowrap; }}
.pill.green {{ background:#E3F6EA; color:#17794A; }}
.pill.blue {{ background:#E4EEFF; color:#1B5BC8; }}
.pill.orange {{ background:#FFF0DC; color:#B8620A; }}
.pill.red {{ background:#FDE7E7; color:#B53030; }}
.pill.grey {{ background:#EEF1F5; color:#4A586E; }}
.pill.purple {{ background:#EFE8FB; color:#6A3FB5; }}

/* ---------- Panels, progress rows, alerts ---------- */
.panel-title {{ font-weight:600; font-size:1rem; color:{TEXT}; margin:.1rem 0 .1rem 0; }}
.panel-sub {{ font-size:.78rem; color:{MUTED}; margin:0 0 .7rem 0; }}
.pbar {{ background:#E8EDF5; border-radius:999px; height:8px; overflow:hidden; }}
.pbar > span {{ display:block; height:100%; border-radius:999px; }}
.prow {{ margin-bottom:.95rem; }}
.prow .top {{ display:flex; justify-content:space-between; align-items:center; gap:.6rem;
    font-size:.88rem; color:{TEXT}; margin-bottom:.3rem; }}
.prow .name {{ font-weight:500; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; flex:1; }}
.prow .pct {{ color:{MUTED}; font-size:.8rem; }}
.alert-card {{ border-radius:8px; padding:.6rem .85rem; margin-bottom:.55rem;
    border-left:4px solid #1F6FEB; background:#EFF6FF; }}
.alert-card.critical {{ background:#FEF2F2; border-left-color:#DC2626; }}
.alert-card.warning {{ background:#FFFBEB; border-left-color:#F59E0B; }}
.alert-card .t {{ font-weight:600; color:{TEXT}; font-size:.88rem; }}
.alert-card .m {{ font-size:.82rem; color:{MUTED}; }}
.alert-card .d {{ font-size:.72rem; color:#8A97AD; margin-top:.15rem; }}

/* ---------- Tables ---------- */
.table-wrap {{ overflow-x:auto; border:1px solid {BORDER}; border-radius:10px; }}
table.dt {{ width:100%; border-collapse:collapse; font-size:.85rem; }}
table.dt th {{ background:{NAVY}; color:#fff; text-align:left; padding:.6rem .8rem;
    font-weight:600; white-space:nowrap; }}
table.dt td {{ padding:.55rem .8rem; border-bottom:1px solid {BORDER}; color:{TEXT}; }}
table.dt tr:last-child td {{ border-bottom:0; }}
table.dt tr:nth-child(even) td {{ background:#F8FAFD; }}

/* ---------- Evidence review ---------- */
.rev-head {{ display:flex; justify-content:space-between; align-items:center; gap:1rem; margin-bottom:.5rem; }}
.rev-title {{ font-weight:700; font-size:1.05rem; color:{TEXT}; }}
.banner {{ display:flex; gap:.85rem; align-items:center; border-radius:12px; padding:.85rem 1.1rem; margin-bottom:.6rem; }}
.banner .big {{ width:44px; height:44px; border-radius:50%; display:flex; align-items:center;
    justify-content:center; font-size:1.3rem; color:#fff; flex:none; }}
.banner .bt {{ font-weight:700; font-size:1.05rem; }}
.banner .bs {{ font-size:.82rem; color:{MUTED}; }}
.banner.ok {{ background:#ECFDF3; border:1px solid #BFE8CF; }}
.banner.ok .big {{ background:#16A34A; }} .banner.ok .bt {{ color:#15803D; }}
.banner.wait {{ background:#FFF8EB; border:1px solid #F7D9A4; }}
.banner.wait .big {{ background:#F59E0B; }} .banner.wait .bt {{ color:#B45309; }}
.banner.bad {{ background:#FEF2F2; border:1px solid #F5C2C2; }}
.banner.bad .big {{ background:#DC2626; }} .banner.bad .bt {{ color:#B91C1C; }}
.stepper {{ display:flex; gap:.5rem; margin:.4rem 0 .8rem 0; flex-wrap:wrap; }}
.step {{ flex:1; min-width:120px; border:1px solid {BORDER}; border-radius:10px; padding:.5rem .65rem; background:#fff; }}
.step .n {{ font-size:.7rem; color:{MUTED}; }}
.step .s {{ font-weight:600; font-size:.84rem; color:{TEXT}; }}
.step.done {{ background:#ECFDF3; border-color:#BFE8CF; }} .step.done .s {{ color:#17794A; }}
.step.active {{ background:#E6F0FF; border-color:#9CC2FF; }} .step.active .s {{ color:#1B5BC8; }}
.step.bad {{ background:#FEF2F2; border-color:#F5C2C2; }} .step.bad .s {{ color:#B53030; }}
.proof {{ border:1px solid {BORDER}; border-radius:10px; margin:.4rem 0 .8rem 0; }}
.proof .hd {{ padding:.55rem .9rem; font-weight:600; font-size:.85rem; border-bottom:1px solid {BORDER};
    color:{TEXT}; background:#FAFBFE; border-radius:10px 10px 0 0; }}
.proof .row {{ display:flex; justify-content:space-between; gap:1rem; padding:.6rem .9rem;
    border-bottom:1px solid {BORDER}; font-size:.86rem; }}
.proof .row:last-child {{ border-bottom:0; }}
.proof .k {{ color:{MUTED}; flex:none; min-width:130px; }}
.proof .v {{ color:{TEXT}; text-align:right; word-break:break-word; }}
[class*="st-key-approve_ev_"] button {{ background:#16A34A !important; border:0 !important; color:#fff !important; }}
[class*="st-key-approve_ev_"] button * {{ color:#fff !important; }}
[class*="st-key-approve_ev_"] button:hover {{ background:#15803D !important; }}
[class*="st-key-reject_ev_"] button {{ background:#fff !important; border:1px solid #F2B8B8 !important; }}
[class*="st-key-reject_ev_"] button * {{ color:#B53030 !important; }}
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
# UI COMPONENTS (cards, pills, progress bars, alerts, tables)
# =====================================================

def _esc(value):
    """Make any text safe to place inside HTML."""
    return _html.escape("" if value is None else str(value))


_KPI_STYLES = {
    "Total Documents": ("📄", "blue"), "Total Tasks": ("📋", "blue"),
    "Total Assignments": ("🗂️", "blue"), "Assigned Tasks": ("📌", "blue"),
    "In Progress": ("⏳", "blue"), "Completed": ("✅", "green"),
    "Approved": ("✅", "green"), "Extracted": ("🧾", "green"),
    "Pending": ("🕒", "orange"), "Pending Review": ("🕒", "orange"),
    "Waiting for review": ("🕒", "orange"), "Evidence Waiting Review": ("🕒", "orange"),
    "Overdue": ("⚠️", "red"), "Rejected": ("⛔", "red"),
    "Unassigned": ("👤", "grey"), "Awaiting Assignment": ("👤", "grey"),
    "Other Statuses": ("📎", "grey"), "Total Evidence": ("📎", "blue"),
    "Total Users": ("👥", "blue"), "Active Users": ("🟢", "green"),
    "Inactive Users": ("⚪", "grey"),
}


def kpi(col, label, value, sub=None, icon=None, tone=None):
    """A KPI card: label, big number, small note and an icon."""

    default_icon, default_tone = _KPI_STYLES.get(label, ("📊", "blue"))

    shown = (
        f"{value:,}"
        if isinstance(value, int) and not isinstance(value, bool)
        else value
    )

    sub_html = f'<div class="sub">{_esc(sub)}</div>' if sub else ""

    col.markdown(
        f'<div class="kpi tone-{tone or default_tone}">'
        f'<div><div class="label">{_esc(label)}</div>'
        f'<div class="value">{_esc(shown)}</div>{sub_html}</div>'
        f'<div class="icon">{icon or default_icon}</div></div>',
        unsafe_allow_html=True
    )


def pill(text_value, tone="grey"):
    return f'<span class="pill {tone}">{_esc(text_value)}</span>'


_STATUS_PILLS = {
    "COMPLETED": ("Completed", "green"), "IN_PROGRESS": ("In Progress", "blue"),
    "PENDING": ("Pending", "orange"), "UNASSIGNED": ("Unassigned", "grey"),
    "SUBMITTED": ("Waiting for review", "orange"), "APPROVED": ("Approved", "green"),
    "REJECTED": ("Changes requested", "red"), "EXTRACTED": ("Extracted", "green"),
    "UPLOADED": ("Uploaded", "blue"), "PENDING_REVIEW": ("Pending review", "orange"),
}


def status_pill(raw):

    label, tone = _STATUS_PILLS.get(
        str(raw or "").upper(),
        (str(raw or "-").replace("_", " ").title(), "grey")
    )

    return pill(label, tone)


def progress_row(name, percent, colour, pill_html=""):

    percent = max(0, min(100, int(round(percent))))

    return (
        f'<div class="prow"><div class="top"><span class="name">{_esc(name)}</span>'
        f'<span class="pct">{percent}%</span>{pill_html}</div>'
        f'<div class="pbar"><span style="width:{percent}%;background:{colour}"></span></div></div>'
    )


def alert_card(kind, title, message, when=None):

    when_html = f'<div class="d">{_esc(when)}</div>' if when else ""

    return (
        f'<div class="alert-card {kind}"><div class="t">{_esc(title)}</div>'
        f'<div class="m">{_esc(message)}</div>{when_html}</div>'
    )


def stepper_html(steps):
    """steps: list of (label, state); state is done, active, bad or todo."""

    parts = []

    for number, (label, state) in enumerate(steps, 1):
        mark = {"done": "✓", "active": "●", "bad": "✕"}.get(state, "○")
        parts.append(
            f'<div class="step {state}"><div class="n">Step {number}</div>'
            f'<div class="s">{mark} {_esc(label)}</div></div>'
        )

    return '<div class="stepper">' + "".join(parts) + "</div>"


def html_table(headers, rows):
    """rows: lists of cells that are already safe HTML (use _esc for text)."""

    head = "".join(f"<th>{_esc(h)}</th>" for h in headers)

    body = "".join(
        "<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>"
        for row in rows
    )

    return (
        '<div class="table-wrap"><table class="dt"><thead><tr>'
        f"{head}</tr></thead><tbody>{body}</tbody></table></div>"
    )


def greeting(name):

    hour = datetime.now().hour

    part = "morning" if hour < 12 else "afternoon" if hour < 17 else "evening"

    return f"Good {part}, {name}"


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

                    log_audit(
                        user, "AI_EXTRACTION_COMPLETED", "document",
                        record["document_id"]
                    )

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

                    log_audit(
                        user, "DOCUMENT_UPLOADED", "document",
                        new_document_id, title
                    )

                    try:

                        with st.spinner(
                            "Reading the PDF and extracting information "
                            "with AI. This can take a minute or two..."
                        ):
                            process_document(user, new_document_id)

                            log_audit(
                                user, "AI_EXTRACTION_COMPLETED", "document",
                                new_document_id
                            )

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
        kpi(col1, "Total Documents", total_docs)
        kpi(col2, "Extracted", extracted_docs)
        kpi(col3, "Other Statuses", total_docs - extracted_docs)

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
# AUDIT TRAIL, NOTIFICATIONS AND ESCALATION
# =====================================================
#
# Rules (change the two numbers below to change the behaviour):
#   - Reminder: a task not yet completed gets a reminder this many
#     days before its due date.
#   - Overdue: when the due date has passed, the officer and the
#     District Administrator are told.
#   - Escalation: when a task is overdue by this many days, the State
#     Administrator and the Department Officer are also told.

REMINDER_DAYS_BEFORE_DUE = 3
ESCALATE_TO_STATE_AFTER_DAYS = 7


_AUDIT_TABLE_SQL = """CREATE TABLE IF NOT EXISTS audit_events (
    event_id INT AUTO_INCREMENT PRIMARY KEY,
    actor_user_id INT NULL,
    actor_name VARCHAR(150) NULL,
    actor_role VARCHAR(80) NULL,
    action VARCHAR(80) NOT NULL,
    record_type VARCHAR(60) NULL,
    record_id INT NULL,
    details VARCHAR(500) NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_audit_created (created_at)
)"""

_NOTIFICATION_TABLE_SQL = """CREATE TABLE IF NOT EXISTS user_notifications (
    notification_id INT AUTO_INCREMENT PRIMARY KEY,
    recipient_user_id INT NOT NULL,
    category VARCHAR(40) NOT NULL,
    message VARCHAR(500) NOT NULL,
    assignment_id INT NULL,
    dedupe_key VARCHAR(120) NULL,
    is_read TINYINT(1) NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_notification_dedupe (recipient_user_id, dedupe_key),
    INDEX idx_notification_user (recipient_user_id, is_read)
)"""

TRACKING_SETUP_SQL = _AUDIT_TABLE_SQL + ";\n\n" + _NOTIFICATION_TABLE_SQL + ";"


@st.cache_resource(show_spinner=False)
def _ensure_tracking_tables():
    """Make sure the audit and notification tables exist.

    Tables that already exist are left alone, so the database user does
    not need permission to create tables once they have been created."""

    from sqlalchemy import inspect as sa_inspect

    existing = set(sa_inspect(engine).get_table_names())

    with engine.begin() as conn:

        if "audit_events" not in existing:
            conn.execute(text(_AUDIT_TABLE_SQL))

        if "user_notifications" not in existing:
            conn.execute(text(_NOTIFICATION_TABLE_SQL))

    return True


def _show_tracking_setup_help(error_text):
    """Explain a missing-table problem and show the commands to fix it."""

    if "denied" in error_text.lower():
        st.error(
            "The database user used by this app is not allowed to create "
            "the two tables that store the audit log and alerts."
        )
    else:
        st.error(f"The audit and alert tables could not be set up: {error_text}")

    st.markdown(
        "Ask whoever manages the database (or open MySQL as an administrator, "
        "such as the `root` user) to run these commands once. Then refresh "
        "this page."
    )

    st.code(TRACKING_SETUP_SQL, language="sql")


def _tracking_setup_problem():
    """Return None when the tables are ready, otherwise the error text."""

    try:
        _ensure_tracking_tables()
        return None
    except Exception as error:
        return str(error)


def log_audit(user, action, record_type=None, record_id=None, details=None):
    """Record an important action. Never stops the real work if it fails."""

    try:

        _ensure_tracking_tables()

        with engine.begin() as conn:
            conn.execute(
                text("""
                    INSERT INTO audit_events (
                        actor_user_id, actor_name, actor_role,
                        action, record_type, record_id, details
                    )
                    VALUES (
                        :uid, :name, :role,
                        :action, :rtype, :rid, :details
                    )
                """),
                {
                    "uid": user.get("user_id") if user else None,
                    "name": user.get("full_name") if user else None,
                    "role": user.get("role_name") if user else None,
                    "action": action,
                    "rtype": record_type,
                    "rid": record_id,
                    "details": (str(details)[:500] if details else None)
                }
            )

    except Exception:
        pass


def notify(recipient_ids, category, message, assignment_id=None, dedupe_key=None):
    """Send an in-app notification. A dedupe key stops repeats."""

    try:

        _ensure_tracking_tables()

        with engine.begin() as conn:
            for recipient_id in set(r for r in recipient_ids if r):
                conn.execute(
                    text("""
                        INSERT IGNORE INTO user_notifications (
                            recipient_user_id, category, message,
                            assignment_id, dedupe_key
                        )
                        VALUES (:r, :c, :m, :a, :d)
                    """),
                    {
                        "r": recipient_id,
                        "c": category,
                        "m": str(message)[:500],
                        "a": assignment_id,
                        "d": dedupe_key
                    }
                )

    except Exception:
        pass


def _short(value, limit=80):

    value = str(value or "").strip()

    return value if len(value) <= limit else value[:limit - 3] + "..."


def _users_with_role(role_name, district_id=None, department_id=None):
    """User ids of active users with a role (optionally in a district/department)."""

    sql = """
        SELECT u.user_id
        FROM users u
        JOIN roles r ON u.role_id = r.role_id
        WHERE r.role_name = :role
          AND u.is_active = 1
    """

    params = {"role": role_name}

    if district_id is not None:
        sql += " AND u.district_id = :district_id"
        params["district_id"] = district_id

    if department_id is not None:
        sql += " AND u.department_id = :department_id"
        params["department_id"] = department_id

    try:
        with engine.connect() as conn:
            return [row[0] for row in conn.execute(text(sql), params)]
    except Exception:
        return []


def _assigned_officer_id(assignment_id):

    try:
        with engine.connect() as conn:
            return conn.execute(
                text("""
                    SELECT assigned_user_id
                    FROM task_assignments
                    WHERE assignment_id = :a
                """),
                {"a": assignment_id}
            ).scalar_one_or_none()
    except Exception:
        return None


@st.cache_data(ttl=600, show_spinner=False)
def run_deadline_checks():
    """Create reminders, overdue alerts and escalations.

    Safe to run often: each alert is created only once. Runs at most
    once every 10 minutes."""

    try:

        _ensure_tracking_tables()

        with engine.connect() as conn:
            rows = conn.execute(text("""
                SELECT
                    ta.assignment_id,
                    ta.due_date,
                    ta.assigned_user_id,
                    ta.district_id,
                    ta.department_id,
                    t.action_description,
                    d.district_name,
                    u.full_name AS officer
                FROM task_assignments ta
                JOIN tasks t ON ta.task_id = t.task_id
                JOIN districts d ON ta.district_id = d.district_id
                LEFT JOIN users u ON ta.assigned_user_id = u.user_id
                WHERE ta.due_date IS NOT NULL
                  AND ta.status <> 'COMPLETED'
            """)).mappings().all()

    except Exception:
        return 0

    today = datetime.now().date()

    district_admins = {}

    handled = 0

    for row in rows:

        due = pd.to_datetime(row["due_date"], errors="coerce")

        if pd.isna(due):
            continue

        due_date = due.date()

        days_left = (due_date - today).days

        task_text = _short(row["action_description"])

        assignment_id = row["assignment_id"]

        officer_id = row["assigned_user_id"]

        district = row["district_name"]

        if row["district_id"] not in district_admins:
            district_admins[row["district_id"]] = _users_with_role(
                "District Administrator",
                district_id=row["district_id"]
            )

        admins = district_admins[row["district_id"]]

        if 0 <= days_left <= REMINDER_DAYS_BEFORE_DUE:

            when = "today" if days_left == 0 else f"in {days_left} day(s)"

            note = "" if officer_id else " No officer has been assigned yet."

            notify(
                [officer_id] if officer_id else admins,
                "REMINDER",
                f"Reminder: \"{task_text}\" ({district}) is due {when}, "
                f"on {due_date:%d %b %Y}.{note}",
                assignment_id,
                f"reminder:{assignment_id}:{due_date}"
            )

            handled += 1

        elif days_left < 0:

            days_late = -days_left

            notify(
                [officer_id] + admins,
                "OVERDUE",
                f"Overdue: \"{task_text}\" ({district}) was due on "
                f"{due_date:%d %b %Y}. Assigned to: "
                f"{row['officer'] or 'no officer'}.",
                assignment_id,
                f"overdue:{assignment_id}:{due_date}"
            )

            handled += 1

            if days_late >= ESCALATE_TO_STATE_AFTER_DAYS:

                notify(
                    _users_with_role("State Administrator")
                    + _users_with_role(
                        "Department Officer",
                        department_id=row["department_id"]
                    ),
                    "ESCALATION",
                    f"Escalation: \"{task_text}\" ({district}) is "
                    f"{days_late} days overdue.",
                    assignment_id,
                    f"escalate:{assignment_id}:{due_date}"
                )

    return handled


def render_notification_bell(user):
    """Bell with unread count at the top of the page."""

    try:

        _ensure_tracking_tables()

        with engine.connect() as conn:

            unread = conn.execute(
                text("""
                    SELECT COUNT(*)
                    FROM user_notifications
                    WHERE recipient_user_id = :u AND is_read = 0
                """),
                {"u": user["user_id"]}
            ).scalar_one()

            items = conn.execute(
                text("""
                    SELECT notification_id, category, message,
                           created_at, is_read
                    FROM user_notifications
                    WHERE recipient_user_id = :u
                    ORDER BY notification_id DESC
                    LIMIT 15
                """),
                {"u": user["user_id"]}
            ).mappings().all()

    except Exception:
        return

    icons = {
        "REMINDER": "⏰", "OVERDUE": "🔴", "ESCALATION": "🚨",
        "TASK": "📌", "EVIDENCE": "📎", "REVIEW": "✅"
    }

    _spacer, bell_column = st.columns([5, 1])

    with bell_column:

        with st.popover(f"🔔 {unread}" if unread else "🔔"):

            if not items:

                st.caption("No notifications yet.")

            for item in items:

                weight = "" if item["is_read"] else "**"

                st.markdown(
                    f"{icons.get(item['category'], '•')} "
                    f"{weight}{item['message']}{weight}"
                )

                st.caption(f"{item['created_at']:%d %b %Y, %H:%M}")

            if unread and st.button("Mark all as read", key="mark_all_read"):

                with engine.begin() as conn:
                    conn.execute(
                        text("""
                            UPDATE user_notifications
                            SET is_read = 1
                            WHERE recipient_user_id = :u
                        """),
                        {"u": user["user_id"]}
                    )

                st.rerun()


def audit_log_page(user):

    require_role(user, ["State Administrator"])

    st.title("Audit Log")

    st.caption("A record of important actions in the system")

    try:

        _ensure_tracking_tables()

        with engine.connect() as conn:
            rows = conn.execute(text("""
                SELECT event_id, created_at, actor_name, actor_role,
                       action, record_type, record_id, details
                FROM audit_events
                ORDER BY event_id DESC
                LIMIT 1000
            """)).mappings().all()

    except Exception as error:

        _show_tracking_setup_help(str(error))
        return

    if not rows:

        st.info("No activity has been recorded yet.")
        return

    log_df = pd.DataFrame([dict(row) for row in rows])

    search_col, action_col = st.columns([2, 1])

    search_text = search_col.text_input(
        "Search",
        placeholder="Search by user or details...",
        key="audit_search"
    ).strip().lower()

    actions = sorted(log_df["action"].dropna().unique().tolist())

    chosen_action = action_col.selectbox(
        "Action",
        ["All Actions"] + actions,
        format_func=lambda a: a.replace("_", " ").title(),
        key="audit_action"
    )

    if search_text:
        log_df = log_df[
            log_df["actor_name"].fillna("").str.lower().str.contains(search_text)
            | log_df["details"].fillna("").str.lower().str.contains(search_text)
        ]

    if chosen_action != "All Actions":
        log_df = log_df[log_df["action"] == chosen_action]

    display_df = pd.DataFrame({
        "When": pd.to_datetime(log_df["created_at"]).dt.strftime("%d %b %Y, %H:%M"),
        "User": log_df["actor_name"].fillna("-"),
        "Role": log_df["actor_role"].fillna("-"),
        "Action": log_df["action"].str.replace("_", " ").str.title(),
        "Record": [
            f"{t} #{i}" if t and pd.notna(i) else "-"
            for t, i in zip(log_df["record_type"], log_df["record_id"])
        ],
        "Details": log_df["details"].fillna("-")
    })

    st.caption(f"Showing {len(display_df)} of the latest 1000 events")

    st.dataframe(display_df, hide_index=True, width="stretch")

    st.download_button(
        "Export log (CSV)",
        data=display_df.to_csv(index=False).encode("utf-8"),
        file_name="audit_log.csv",
        mime="text/csv"
    )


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
                          AND role_id = (
                              SELECT role_id
                              FROM roles
                              WHERE role_name = 'District Department Officer'
                          )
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

        try:
            with engine.connect() as conn:
                auto_assigned = conn.execute(
                    text("""
                        SELECT ta.assignment_id, ta.assigned_user_id,
                               t.action_description
                        FROM task_assignments ta
                        JOIN tasks t ON ta.task_id = t.task_id
                        WHERE t.extraction_id = :e
                          AND ta.assigned_user_id IS NOT NULL
                    """),
                    {"e": extraction_id}
                ).mappings().all()

            for item in auto_assigned:
                notify(
                    [item["assigned_user_id"]], "TASK",
                    "New task assigned: "
                    f"\"{_short(item['action_description'])}\"",
                    item["assignment_id"]
                )
        except Exception:
            pass

    with engine.connect() as conn:
        final_tasks = conn.execute(
            text(count_tasks), {"e": extraction_id}
        ).scalar_one()
        final_assignments = conn.execute(
            text(count_assignments), {"e": extraction_id}
        ).scalar_one()

    log_audit(
        user, "TASKS_CREATED", "extraction", extraction_id,
        f"{final_tasks} task(s), {final_assignments} assignment(s)"
    )

    return final_tasks, final_assignments


def _clean_deadlines(lines):
    """Find the real dates inside deadline text, even when they have labels.

    Example: "Final report submission by DEO, Puri: 10 December 2026"
    becomes "10 December 2026". Dates are returned latest first, because
    task creation uses the first date in the list (the final deadline).
    """

    month_names = (
        "january|february|march|april|may|june|july|august|"
        "september|october|november|december|"
        "jan|feb|mar|apr|jun|jul|aug|sept|sep|oct|nov|dec"
    )

    day_month_year = re.compile(
        r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(" + month_names + r")\.?,?\s+(\d{4})\b",
        re.IGNORECASE
    )

    month_day_year = re.compile(
        r"\b(" + month_names + r")\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})\b",
        re.IGNORECASE
    )

    iso_date = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")

    slash_date = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")

    month_numbers = {
        name: number for number, name in enumerate(
            ["jan", "feb", "mar", "apr", "may", "jun",
             "jul", "aug", "sep", "oct", "nov", "dec"], start=1
        )
    }

    found = set()

    def add(year, month, day):
        try:
            found.add(datetime(int(year), int(month), int(day)).date())
        except ValueError:
            pass  # not a real date, such as 31 February

    if isinstance(lines, str):
        lines = [lines]

    for line in lines or []:

        text_line = str(line)

        for day, month, year in day_month_year.findall(text_line):
            add(year, month_numbers[month[:3].lower()], day)

        for month, day, year in month_day_year.findall(text_line):
            add(year, month_numbers[month[:3].lower()], day)

        for year, month, day in iso_date.findall(text_line):
            add(year, month, day)

        for day, month, year in slash_date.findall(text_line):
            add(year, month, day)

    return [
        d.strftime("%d %B %Y")
        for d in sorted(found, reverse=True)
    ]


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

            important_fields = {
                "document_title": "Title",
                "order_number": "Order number",
                "issuing_authority": "Issuing authority",
                "issue_date": "Issue date",
                "deadline": "Deadline",
                "responsible_authority": "Responsible authority",
                "district_applicability": "District applicability",
                "required_actions": "Required actions"
            }

            missing_fields = [
                label for key, label in important_fields.items()
                if not ai_data.get(key)
                or (
                    isinstance(ai_data.get(key), str)
                    and not ai_data.get(key).strip()
                )
            ]

            if missing_fields:
                st.warning(
                    "The AI could not find: " + ", ".join(missing_fields)
                    + ". Please check the original PDF text and fill these "
                    "in if needed."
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
                        help="Labels are fine. When you save, the dates are "
                             "picked out and the latest date is used as the "
                             "order deadline.",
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
                        "deadline": _clean_deadlines(deadlines.splitlines()),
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

                    log_audit(
                        user, "EXTRACTION_CORRECTED", "extraction", selected_id
                    )

                    st.success("Corrections saved successfully.")

                    if deadlines.strip() and not _clean_deadlines(
                        deadlines.splitlines()
                    ):
                        st.warning(
                            "No valid date was found in the Deadline box, so "
                            "tasks will have no due date. Use a date such as "
                            "10 December 2026."
                        )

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

                            log_audit(
                                user, "EXTRACTION_APPROVED", "extraction",
                                selected_id
                            )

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

                        log_audit(
                            user, "EXTRACTION_REJECTED", "extraction",
                            selected_id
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

    kpi(col1, "Assigned Tasks", len(assignments))
    kpi(col2, "Pending", count_status("PENDING"))
    kpi(col3, "In Progress", count_status("IN_PROGRESS"))
    kpi(col4, "Completed", count_status("COMPLETED"))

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
                        "Due Date": str(a["due_date"]) if a["due_date"] else "Not specified",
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
                                    "Attach Evidence (required to mark as Completed)",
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

                                        existing_evidence = latest_records.get(task["assignment_id"])

                                        evidence_on_file = bool(existing_evidence) and (
                                            existing_evidence["evidence_status"] or "SUBMITTED"
                                        ) in ("SUBMITTED", "APPROVED")

                                        if (
                                            new_status == "COMPLETED"
                                            and uploaded_evidence is None
                                            and not evidence_on_file
                                        ):
                                            raise ValueError(
                                                "Please attach evidence before marking the task "
                                                "as completed."
                                            )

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

                                        log_audit(
                                            user, "TASK_STATUS_UPDATED", "assignment",
                                            task["assignment_id"], f"Status set to {new_status}"
                                        )

                                        if evidence_path:

                                            log_audit(
                                                user, "EVIDENCE_SUBMITTED", "assignment",
                                                task["assignment_id"]
                                            )

                                            notify(
                                                _users_with_role(
                                                    "District Administrator",
                                                    district_id=user["district_id"]
                                                ),
                                                "EVIDENCE",
                                                "Evidence submitted for "
                                                f"\"{_short(task['action_description'])}\" by "
                                                f"{user['full_name']}. Waiting for your review.",
                                                task["assignment_id"]
                                            )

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

                    render_evidence_card(user, record, "view", "officer")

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

                                        log_audit(
                                            user, "EVIDENCE_RESUBMITTED", "assignment",
                                            record["assignment_id"]
                                        )

                                        notify(
                                            _users_with_role(
                                                "District Administrator",
                                                district_id=user["district_id"]
                                            ),
                                            "EVIDENCE",
                                            "Corrected evidence submitted for "
                                            f"\"{_short(record['action_description'])}\". "
                                            "Waiting for your review.",
                                            record["assignment_id"]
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

    kpi(col1, "Total Tasks", summary["total_tasks"])
    kpi(col2, "Total Assignments", summary["total_assignments"])
    kpi(col3, "In Progress", summary["in_progress_assignments"])
    kpi(col4, "Completed", summary["completed_assignments"])

    col5, col6, col7 = st.columns(3)

    kpi(col5, "Pending", summary["pending_assignments"])
    kpi(col6, "Unassigned", summary["unassigned_assignments"])
    kpi(col7, "Overdue", summary["overdue_assignments"])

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

                    render_evidence_card(user, record, "review", "da")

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
                            "Due Date": str(a["due_date"]) if a["due_date"] else "Not specified",
                            "Status": _status_label(a["status"])
                        }
                        for a in shown
                    ]),
                    hide_index=True,
                    width="stretch"
                )


# =====================================================
# DASHBOARD SCREENS (new look)
# =====================================================

_ALERT_KINDS = {
    "ESCALATION": ("critical", "Escalation"),
    "OVERDUE": ("critical", "Overdue task"),
    "REMINDER": ("warning", "Deadline reminder"),
    "TASK": ("info", "New task"),
    "EVIDENCE": ("info", "Evidence submitted"),
    "REVIEW": ("info", "Evidence reviewed"),
}


def _go_to(page):
    st.session_state.nav_page = page
    st.rerun()


def _unread_count(user_id):

    try:
        _ensure_tracking_tables()
        with engine.connect() as conn:
            return conn.execute(
                text("""
                    SELECT COUNT(*)
                    FROM user_notifications
                    WHERE recipient_user_id = :u AND is_read = 0
                """),
                {"u": user_id}
            ).scalar_one()
    except Exception:
        return 0


def _load_alerts(user, limit):

    try:
        _ensure_tracking_tables()
        with engine.connect() as conn:
            rows = conn.execute(
                text("""
                    SELECT notification_id, category, message,
                           created_at, is_read
                    FROM user_notifications
                    WHERE recipient_user_id = :u
                    ORDER BY notification_id DESC
                    LIMIT :n
                """),
                {"u": user["user_id"], "n": limit}
            ).mappings().all()
        return [dict(row) for row in rows]
    except Exception:
        return []


def _alert_cards_html(alerts):

    cards = []

    for item in alerts:

        kind, title = _ALERT_KINDS.get(item["category"], ("info", "Notice"))

        when = item["created_at"]
        when_text = when.strftime("%d %b %Y, %H:%M") if hasattr(when, "strftime") else str(when)

        cards.append(alert_card(kind, title, item["message"], when_text))

    return "".join(cards)


def _today():
    return pd.Timestamp.today().normalize()


def _is_overdue(assignment):

    due = pd.to_datetime(assignment.get("due_date"), errors="coerce")

    return bool(
        pd.notna(due)
        and due < _today()
        and str(assignment.get("status") or "").upper() != "COMPLETED"
    )


def _district_performance(assignments):

    stats = {}

    for a in assignments:

        name = a.get("district_name") or "-"

        s = stats.setdefault(name, {
            "total": 0, "COMPLETED": 0, "IN_PROGRESS": 0,
            "PENDING": 0, "UNASSIGNED": 0, "overdue": 0
        })

        s["total"] += 1

        status = str(a.get("status") or "").upper()

        if status in s:
            s[status] += 1

        if _is_overdue(a):
            s["overdue"] += 1

    rows = []

    for name, s in stats.items():

        pct = round(s["COMPLETED"] * 100 / s["total"]) if s["total"] else 0

        if s["total"] and s["COMPLETED"] == s["total"]:
            label, tone = "Completed", "green"
        elif s["overdue"] and pct < 50:
            label, tone = "Escalate", "red"
        elif s["overdue"] or s["UNASSIGNED"]:
            label, tone = "Monitor", "orange"
        else:
            label, tone = "On track", "blue"

        rows.append({"name": name, "pct": pct, "label": label, "tone": tone, **s})

    rows.sort(key=lambda r: (-r["overdue"], r["pct"], r["name"]))

    return rows


def _order_progress(assignments):

    groups = {}

    for a in assignments:

        title = a.get("document_title") or "Untitled order"

        g = groups.setdefault(title, {"total": 0, "done": 0, "overdue": 0})

        g["total"] += 1

        if str(a.get("status") or "").upper() == "COMPLETED":
            g["done"] += 1

        if _is_overdue(a):
            g["overdue"] += 1

    result = []

    for title, g in groups.items():

        pct = round(g["done"] * 100 / g["total"]) if g["total"] else 0

        if g["done"] == g["total"]:
            label, tone, colour = "Completed", "green", "#1E9E5A"
        elif g["overdue"]:
            label, tone, colour = "Delayed", "red", "#DC2626"
        elif pct >= 50:
            label, tone, colour = "On Track", "green", "#1E9E5A"
        else:
            label, tone, colour = "In Progress", "orange", "#F2A33A"

        result.append({
            "title": title, "pct": pct, "label": label,
            "tone": tone, "colour": colour, "overdue": g["overdue"]
        })

    result.sort(key=lambda r: (-r["overdue"], r["pct"], r["title"]))

    return result[:6]


def state_admin_dashboard(user):

    import altair as alt

    st.title(greeting(user["full_name"]))

    st.caption("Government Order Management Dashboard")

    try:
        summary = get_task_monitoring_summary(user)
        assignments = get_all_task_assignments(user)
        evidence_records = get_task_evidence(user)
    except Exception as error:
        st.error(f"Unable to load the dashboard: {error}")
        return

    total_assignments = summary["total_assignments"]
    completed = summary["completed_assignments"]
    percent_done = (
        round(completed * 100 / total_assignments) if total_assignments else 0
    )
    district_count = len({
        a.get("district_name") for a in assignments if a.get("district_name")
    })
    waiting_evidence = sum(
        1 for r in evidence_records
        if (r.get("evidence_status") or "SUBMITTED") == "SUBMITTED"
    )

    c1, c2, c3, c4, c5 = st.columns(5)

    kpi(c1, "Total Tasks", summary["total_tasks"],
        sub=f"across {district_count} district(s)")
    kpi(c2, "Total Assignments", total_assignments, sub="district-wise")
    kpi(c3, "Completed", completed, sub=f"{percent_done}% completion")
    kpi(c4, "In Progress", summary["in_progress_assignments"], sub="active")
    kpi(c5, "Overdue", summary["overdue_assignments"], sub="past due date")

    st.markdown('<div style="height:.5rem"></div>', unsafe_allow_html=True)

    d1, d2, d3 = st.columns(3)

    kpi(d1, "Pending", summary["pending_assignments"], sub="not started")
    kpi(d2, "Awaiting Assignment", summary["unassigned_assignments"],
        sub="need an officer")
    kpi(d3, "Evidence Waiting Review", waiting_evidence,
        sub="with district administrators")

    st.markdown('<div style="height:.4rem"></div>', unsafe_allow_html=True)

    overview_tab, evidence_tab = st.tabs(
        ["Overview", "Evidence Monitoring"]
    )

    status_colors = {
        "Completed": "#1E9E5A",
        "In Progress": "#1F6FEB",
        "Pending": "#F2A33A"
    }

    status_labels = {
        "COMPLETED": "Completed",
        "IN_PROGRESS": "In Progress",
        "PENDING": "Pending"
    }

    # ---------------------------------------------
    # OVERVIEW
    # ---------------------------------------------

    with overview_tab:

        left, right = st.columns([1, 1.6])

        with left:

            with st.container(border=True):

                st.markdown(
                    '<div class="panel-title">Implementation Overview</div>'
                    '<div class="panel-sub">Assignments by status</div>',
                    unsafe_allow_html=True
                )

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

                    centre_text = alt.Chart(
                        pd.DataFrame({
                            "t": [f"{round(counts['Completed'] * 100 / total_counted)}%"]
                        })
                    ).mark_text(
                        size=28, fontWeight="bold", color="#0F1B33"
                    ).encode(text="t:N")

                    st.altair_chart(
                        alt.layer(donut, centre_text).properties(height=260),
                        width="stretch"
                    )

        with right:

            with st.container(border=True):

                st.markdown(
                    '<div class="panel-title">District-wise Progress</div>'
                    '<div class="panel-sub">Completed, in progress and pending '
                    'assignments in each district</div>',
                    unsafe_allow_html=True
                )

                rows = [
                    {
                        "District": a["district_name"],
                        "Status": status_labels[str(a.get("status") or "").upper()]
                    }
                    for a in assignments
                    if str(a.get("status") or "").upper() in status_labels
                ]

                if rows:

                    district_df = (
                        pd.DataFrame(rows)
                        .groupby(["District", "Status"])
                        .size()
                        .reset_index(name="Count")
                    )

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
                        height=max(260, district_df["District"].nunique() * 22)
                    )

                    st.altair_chart(bars, width="stretch")

                else:

                    st.info("No district assignments to show yet.")

        order_col, alert_col = st.columns([1.5, 1])

        with order_col:

            with st.container(border=True):

                st.markdown(
                    '<div class="panel-title">Progress by Government Order</div>'
                    '<div class="panel-sub">Share of assignments completed '
                    'for each order</div>',
                    unsafe_allow_html=True
                )

                orders = _order_progress(assignments)

                if orders:

                    st.markdown(
                        "".join(
                            progress_row(
                                o["title"], o["pct"], o["colour"],
                                pill(o["label"], o["tone"])
                            )
                            for o in orders
                        ),
                        unsafe_allow_html=True
                    )

                else:

                    st.info("No orders to show yet.")

        with alert_col:

            with st.container(border=True):

                unread = _unread_count(user["user_id"])

                st.markdown(
                    '<div class="panel-title">Quick Alerts '
                    + (pill(f"{unread} new", "red") if unread else "")
                    + '</div><div class="panel-sub">Latest reminders and '
                    'escalations</div>',
                    unsafe_allow_html=True
                )

                alerts = _load_alerts(user, 3)

                if alerts:
                    st.markdown(_alert_cards_html(alerts), unsafe_allow_html=True)
                else:
                    st.caption("No alerts yet.")

                if st.button(
                    "View all alerts",
                    key="dash_view_alerts",
                    width="stretch"
                ):
                    _go_to("Alerts")

        with st.container(border=True):

            performance = _district_performance(assignments)

            st.markdown(
                '<div class="panel-title">District Performance</div>'
                '<div class="panel-sub">Districts needing attention are '
                'listed first</div>',
                unsafe_allow_html=True
            )

            if performance:

                table_rows = []

                for r in performance[:10]:

                    overdue_cell = (
                        f'<b style="color:#B53030">{r["overdue"]}</b>'
                        if r["overdue"] else '<span style="color:#8A97AD">0</span>'
                    )

                    bar = (
                        '<div style="display:flex;align-items:center;gap:.5rem">'
                        '<div class="pbar" style="width:80px"><span style="width:'
                        f'{r["pct"]}%;background:#1E9E5A"></span></div>{r["pct"]}%</div>'
                    )

                    table_rows.append([
                        f'<b>{_esc(r["name"])}</b>', r["total"], r["COMPLETED"],
                        r["IN_PROGRESS"], r["PENDING"], r["UNASSIGNED"],
                        overdue_cell, bar, pill(r["label"], r["tone"])
                    ])

                st.markdown(
                    html_table(
                        ["District", "Total", "Completed", "In Progress",
                         "Pending", "Unassigned", "Overdue", "Completion",
                         "Status"],
                        table_rows
                    ),
                    unsafe_allow_html=True
                )

                if len(performance) > 10:
                    st.caption(
                        f"Showing 10 of {len(performance)} districts. "
                        "Open Task Assignments to see all of them."
                    )

            else:

                st.info("No district data to show yet.")

        docs_col, action_col = st.columns([1.5, 1])

        with docs_col:

            with st.container(border=True):

                st.markdown(
                    '<div class="panel-title">Recent Documents</div>',
                    unsafe_allow_html=True
                )

                try:
                    recent = get_all_documents(user)[:3]
                except Exception:
                    recent = []

                if recent:

                    rows_html = "".join(
                        '<div class="row"><span class="k" style="min-width:0">'
                        f'📄 {_esc(_short(doc["title"], 60))}</span>'
                        f'<span class="v">{status_pill(doc["processing_status"])}'
                        '</span></div>'
                        for doc in recent
                    )

                    st.markdown(
                        f'<div class="proof">{rows_html}</div>',
                        unsafe_allow_html=True
                    )

                else:

                    st.caption("No documents uploaded yet.")

                if st.button(
                    "View all documents",
                    key="dash_view_docs",
                    width="stretch"
                ):
                    _go_to("Document Library")

        with action_col:

            with st.container(border=True):

                st.markdown(
                    '<div class="panel-title">Quick Actions</div>'
                    '<div class="panel-sub">Jump to the next job</div>',
                    unsafe_allow_html=True
                )

                try:
                    pending_reviews = len(get_pending_extractions(user))
                except Exception:
                    pending_reviews = 0

                if st.button(
                    "Upload a document",
                    key="dash_upload",
                    width="stretch"
                ):
                    _go_to("Upload Documents")

                if st.button(
                    f"Review pending extractions ({pending_reviews})",
                    key="dash_review",
                    width="stretch"
                ):
                    _go_to("AI Review & Approval")

                if st.button(
                    f"Assign officers ({summary['unassigned_assignments']})",
                    key="dash_assign",
                    width="stretch"
                ):
                    _go_to("Task Assignments")

    # ---------------------------------------------
    # EVIDENCE MONITORING
    # ---------------------------------------------

    with evidence_tab:

        try:
            district_names = {
                district_id: name
                for name, district_id in get_district_options().items()
            }
        except Exception:
            district_names = {}

        def district_label(district_id):
            return district_names.get(district_id, str(district_id))

        def count_evidence(name):
            return sum(
                1 for r in evidence_records
                if (r.get("evidence_status") or "SUBMITTED") == name
            )

        e1, e2, e3, e4 = st.columns(4)

        kpi(e1, "Total Evidence", len(evidence_records))
        kpi(e2, "Pending Review", count_evidence("SUBMITTED"))
        kpi(e3, "Approved", count_evidence("APPROVED"))
        kpi(e4, "Rejected", count_evidence("REJECTED"))

        st.markdown('<div style="height:.5rem"></div>', unsafe_allow_html=True)

        if not evidence_records:

            st.info("No evidence has been submitted yet.")

        else:

            with st.container(border=True):

                st.markdown(
                    '<div class="panel-title">District-wise Evidence Summary</div>',
                    unsafe_allow_html=True
                )

                summary_rows = {}

                for r in evidence_records:

                    name = district_label(r.get("district_id"))

                    row = summary_rows.setdefault(name, {
                        "District": name, "Total": 0, "Pending": 0,
                        "Approved": 0, "Rejected": 0
                    })

                    row["Total"] += 1

                    status = r.get("evidence_status") or "SUBMITTED"

                    if status == "SUBMITTED":
                        row["Pending"] += 1
                    elif status == "APPROVED":
                        row["Approved"] += 1
                    elif status == "REJECTED":
                        row["Rejected"] += 1

                st.dataframe(
                    pd.DataFrame(list(summary_rows.values())),
                    hide_index=True,
                    width="stretch",
                    height=220
                )

            with st.container(border=True):

                st.markdown(
                    '<div class="panel-title">Evidence Submission Details</div>',
                    unsafe_allow_html=True
                )

                st.dataframe(
                    pd.DataFrame([
                        {
                            "Task": r.get("action_description"),
                            "Government Order": r.get("document_title"),
                            "District": district_label(r.get("district_id")),
                            "Uploaded By": r.get("uploaded_by"),
                            "Progress": str(r.get("new_status") or "").replace("_", " ").title(),
                            "Evidence Status": _evidence_label(r.get("evidence_status"))
                        }
                        for r in evidence_records
                    ]),
                    hide_index=True,
                    width="stretch",
                    height=300
                )


def alerts_page(user):

    st.title("Alerts")

    st.caption("Reminders, overdue tasks and escalations sent to you")

    problem = _tracking_setup_problem()

    if problem:
        _show_tracking_setup_help(problem)
        return

    alerts = _load_alerts(user, 200)

    unread = sum(1 for a in alerts if not a["is_read"])

    critical = sum(
        1 for a in alerts if a["category"] in ("OVERDUE", "ESCALATION")
    )

    c1, c2, c3 = st.columns(3)

    kpi(c1, "Total Alerts", len(alerts), icon="🔔")
    kpi(c2, "Unread", unread, tone="orange", icon="📬")
    kpi(c3, "Overdue and Escalations", critical, tone="red", icon="🚨")

    st.markdown('<div style="height:.5rem"></div>', unsafe_allow_html=True)

    show_col, type_col, button_col = st.columns(
        [1, 1, 1], vertical_alignment="bottom"
    )

    show = show_col.selectbox(
        "Show", ["All", "Unread only"], key="alerts_show"
    )

    kinds = ["All types"] + [
        label for _kind, label in _ALERT_KINDS.values()
    ]

    chosen_kind = type_col.selectbox("Type", kinds, key="alerts_type")

    if button_col.button(
        "Mark all as read",
        key="alerts_mark_read",
        width="stretch"
    ):

        with engine.begin() as conn:
            conn.execute(
                text("""
                    UPDATE user_notifications
                    SET is_read = 1
                    WHERE recipient_user_id = :u
                """),
                {"u": user["user_id"]}
            )

        st.rerun()

    shown = [
        a for a in alerts
        if (show == "All" or not a["is_read"])
        and (
            chosen_kind == "All types"
            or _ALERT_KINDS.get(a["category"], ("", ""))[1] == chosen_kind
        )
    ]

    if not shown:

        st.info("No alerts to show.")

    else:

        st.markdown(_alert_cards_html(shown[:60]), unsafe_allow_html=True)

        if len(shown) > 60:
            st.caption(f"Showing the latest 60 of {len(shown)} alerts.")


# =====================================================
# EVIDENCE REVIEW CARD (shared by officer and administrator)
# =====================================================

def render_evidence_card(user, record, mode, key_prefix):
    """mode is 'review' (District Administrator) or 'view' (officer)."""

    status = record["evidence_status"] or "SUBMITTED"

    st.markdown(
        '<div class="rev-head"><div class="rev-title">Review: '
        f'{_esc(_short(record["action_description"], 90))}</div>'
        f'{status_pill(status)}</div>',
        unsafe_allow_html=True
    )

    submitted_col, banner_col = st.columns([1, 1.3])

    with submitted_col:

        submitted_at = record.get("created_at") or record.get("submitted_at")

        when = (
            '<br><span style="color:#5B6B85;font-size:.8rem">'
            f'{_esc(submitted_at)}</span>'
            if submitted_at else ""
        )

        st.markdown(
            '<div class="proof"><div class="row"><span class="k">Submitted by'
            f'</span><span class="v"><b>{_esc(record["uploaded_by"])}</b>{when}'
            '</span></div></div>',
            unsafe_allow_html=True
        )

    with banner_col:

        if status == "APPROVED":
            kind, mark, title = "ok", "✓", "Verified"
            note = record.get("review_remarks") or "All proof items look good."
        elif status == "REJECTED":
            kind, mark, title = "bad", "✕", "Changes requested"
            note = record.get("review_remarks") or "Please correct and resubmit."
        else:
            kind, mark, title = "wait", "…", "Waiting for review"
            note = (
                "Please review the proof below and decide."
                if mode == "review"
                else "The District Administrator has not reviewed this yet."
            )

        st.markdown(
            f'<div class="banner {kind}"><div class="big">{mark}</div><div>'
            f'<div class="bt">{title}</div><div class="bs">{_esc(note)}</div>'
            '</div></div>',
            unsafe_allow_html=True
        )

    final_step = {
        "APPROVED": ("Approved and closed", "done"),
        "REJECTED": ("Changes requested", "bad")
    }.get(status, ("Approved and closed", "todo"))

    st.markdown(
        stepper_html([
            ("Work reported", "done"),
            ("Proof submitted", "done"),
            ("Under review", "active" if status == "SUBMITTED" else "done"),
            final_step
        ]),
        unsafe_allow_html=True
    )

    evidence_name = (
        Path(str(record["evidence_path"])).name
        if record.get("evidence_path") else "No file"
    )

    extension = Path(evidence_name).suffix.lower()

    file_icon = {
        ".pdf": "📄", ".docx": "📝", ".jpg": "🖼️",
        ".jpeg": "🖼️", ".png": "🖼️"
    }.get(extension, "📎")

    st.markdown(
        '<div class="proof"><div class="hd">Proof Summary</div>'
        '<div class="row"><span class="k">Government order</span>'
        f'<span class="v">{_esc(record["document_title"])}</span></div>'
        '<div class="row"><span class="k">Progress reported</span>'
        f'<span class="v">{status_pill(record["new_status"])}</span></div>'
        '<div class="row"><span class="k">Officer notes</span>'
        f'<span class="v">{_esc(record["remarks"] or "No notes")}</span></div>'
        '<div class="row"><span class="k">Evidence file</span>'
        f'<span class="v">{file_icon} {_esc(evidence_name)}</span></div></div>',
        unsafe_allow_html=True
    )

    if record.get("evidence_path"):

        evidence_file = Path(__file__).resolve().parent / record["evidence_path"]

        if extension in (".jpg", ".jpeg", ".png") and evidence_file.exists():
            st.image(str(evidence_file), width=260)

        _evidence_download_button(
            record,
            f"{key_prefix}_download_{record['update_id']}"
        )

    if mode == "review" and status == "SUBMITTED":

        with st.form(key=f"{key_prefix}_review_{record['update_id']}"):

            review_remarks = st.text_area(
                "Manager Notes (optional for approval, required to request changes)",
                placeholder="Add a note before approving..."
            )

            reject_col, approve_col = st.columns(2)

            reject = reject_col.form_submit_button(
                "Request Changes",
                key=f"reject_ev_{record['update_id']}",
                width="stretch"
            )

            approve = approve_col.form_submit_button(
                "Approve & Close",
                key=f"approve_ev_{record['update_id']}",
                width="stretch"
            )

            if approve or reject:

                if reject and not review_remarks.strip():

                    st.error(
                        "Please add a note explaining what must be changed."
                    )

                else:

                    success, message = review_task_evidence(
                        user=user,
                        update_id=record["update_id"],
                        decision="APPROVED" if approve else "REJECTED",
                        review_remarks=review_remarks.strip()
                    )

                    if success:

                        decision_text = "APPROVED" if approve else "REJECTED"

                        log_audit(
                            user, f"EVIDENCE_{decision_text}", "evidence",
                            record["update_id"], review_remarks.strip() or None
                        )

                        notify(
                            [_assigned_officer_id(record["assignment_id"])],
                            "REVIEW",
                            "Your evidence for "
                            f"\"{_short(record['action_description'])}\" was "
                            f"{decision_text.lower()}."
                            + (
                                f" Remarks: {review_remarks.strip()}"
                                if review_remarks.strip() else ""
                            ),
                            record["assignment_id"]
                        )

                        st.session_state.admin_flash = ("success", message)

                        st.rerun()

                    else:

                        st.error(message)

    elif record.get("reviewed_at"):

        st.caption(f"Reviewed at: {record['reviewed_at']}")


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

        kpi(col1, "Total Assignments", total)
        kpi(col2, "Unassigned", count_status("UNASSIGNED"))
        kpi(col3, "Pending", count_status("PENDING"))
        kpi(col4, "In Progress", count_status("IN_PROGRESS"))
        kpi(col5, "Completed", count_status("COMPLETED"))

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
                "Due Date": str(a["due_date"]) if a["due_date"] else "Not specified",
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

                        log_audit(
                            user, "TASK_ASSIGNED", "assignment",
                            assignment["assignment_id"],
                            f"Assigned to {selected_officer}"
                        )

                        notify(
                            [officer_options[selected_officer]], "TASK",
                            "New task assigned: "
                            f"\"{_short(assignment['action_description'])}\" "
                            f"({assignment['district_name']})",
                            assignment["assignment_id"]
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


# =====================================================
# DEPARTMENT OFFICER DASHBOARD (monitoring, read-only)
# =====================================================

def _get_department_assignments(user):
    """All task assignments of the officer's department, in every district."""

    require_role(user, ["Department Officer"])

    query = text("""
        SELECT
            ta.assignment_id,
            ta.status,
            ta.due_date,
            d.district_name,
            t.action_description,
            doc.title AS document_title,
            u.full_name AS assigned_officer
        FROM task_assignments ta
        JOIN districts d
            ON ta.district_id = d.district_id
        JOIN tasks t
            ON ta.task_id = t.task_id
        JOIN documents doc
            ON t.document_id = doc.document_id
        LEFT JOIN users u
            ON ta.assigned_user_id = u.user_id
        WHERE ta.department_id = :department_id
        ORDER BY d.district_name, ta.task_id
    """)

    with engine.connect() as conn:
        rows = conn.execute(
            query,
            {"department_id": user["department_id"]}
        ).mappings().all()

    return [dict(row) for row in rows]


def department_officer_dashboard(user):

    import altair as alt

    _mark_new_evidence_as_submitted()

    try:

        assignments = _get_department_assignments(user)

        evidence_records = get_task_evidence(user)

        with engine.connect() as conn:
            department_name = conn.execute(
                text("""
                    SELECT department_name
                    FROM departments
                    WHERE department_id = :d
                """),
                {"d": user["department_id"]}
            ).scalar_one_or_none()

    except Exception as error:

        st.error(f"Unable to load department information: {error}")
        return

    st.caption(
        f"Monitoring {department_name or 'your department'} tasks "
        "across all districts."
    )

    if not assignments:

        st.info(
            "No tasks have been assigned for your department yet."
        )
        return

    # ---------------------------------------------
    # SUMMARY CARDS
    # ---------------------------------------------

    today = pd.Timestamp.today().normalize()

    def count_status(name):
        return sum(1 for a in assignments if a["status"] == name)

    def is_overdue(a):
        due = pd.to_datetime(a["due_date"], errors="coerce")
        return bool(
            pd.notna(due) and due < today and a["status"] != "COMPLETED"
        )

    overdue_count = sum(1 for a in assignments if is_overdue(a))

    waiting_count = sum(
        1 for r in evidence_records
        if (r["evidence_status"] or "SUBMITTED") == "SUBMITTED"
    )

    col1, col2, col3, col4 = st.columns(4)

    kpi(col1, "Total Assignments", len(assignments))
    kpi(col2, "In Progress", count_status("IN_PROGRESS"))
    kpi(col3, "Completed", count_status("COMPLETED"))
    kpi(col4, "Overdue", overdue_count)

    col5, col6, col7 = st.columns(3)

    kpi(col5, "Unassigned", count_status("UNASSIGNED"))
    kpi(col6, "Pending", count_status("PENDING"))
    kpi(col7, "Evidence Waiting Review", waiting_count)

    overview_tab, tasks_tab, evidence_tab = st.tabs(
        ["Overview", "Assignments", "Evidence"]
    )

    status_labels = {
        "COMPLETED": "Completed",
        "IN_PROGRESS": "In Progress",
        "PENDING": "Pending",
        "UNASSIGNED": "Unassigned"
    }

    status_colors = {
        "Completed": "#1E9E5A",
        "In Progress": "#1F6FEB",
        "Pending": "#F2A33A",
        "Unassigned": "#9AA5B8"
    }

    # ---------------------------------------------
    # OVERVIEW
    # ---------------------------------------------

    with overview_tab:

        left, right = st.columns([1, 1.6])

        counts = {
            label: count_status(raw)
            for raw, label in status_labels.items()
        }

        total_counted = sum(counts.values())

        with left:

            st.markdown("**Implementation Overview**")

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

        with right:

            st.markdown("**District-wise Progress**")

            district_rows = [
                {
                    "District": a["district_name"],
                    "Status": status_labels.get(a["status"], a["status"])
                }
                for a in assignments
            ]

            district_df = (
                pd.DataFrame(district_rows)
                .groupby(["District", "Status"])
                .size()
                .reset_index(name="Count")
            )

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
                height=max(280, district_df["District"].nunique() * 22)
            )

            st.altair_chart(bars, width="stretch")

    # ---------------------------------------------
    # ASSIGNMENTS
    # ---------------------------------------------

    with tasks_tab:

        search_col, district_col, status_col = st.columns([2, 1, 1])

        search_text = search_col.text_input(
            "Search",
            placeholder="Search by task or government order...",
            key="dept_task_search"
        ).strip().lower()

        selected_district = district_col.selectbox(
            "District",
            ["All Districts"] + sorted(
                set(a["district_name"] for a in assignments)
            ),
            key="dept_task_district"
        )

        selected_status = status_col.selectbox(
            "Status",
            ["All Statuses", "UNASSIGNED", "PENDING",
             "IN_PROGRESS", "COMPLETED"],
            format_func=lambda s: s.replace("_", " ").title(),
            key="dept_task_status"
        )

        shown = [
            a for a in assignments
            if (
                not search_text
                or search_text in str(a["action_description"]).lower()
                or search_text in str(a["document_title"]).lower()
            )
            and (
                selected_district == "All Districts"
                or a["district_name"] == selected_district
            )
            and (
                selected_status == "All Statuses"
                or a["status"] == selected_status
            )
        ]

        st.caption(
            f"Showing {len(shown)} of {len(assignments)} assignments"
        )

        if shown:

            tasks_df = pd.DataFrame([
                {
                    "Task": a["action_description"],
                    "District": a["district_name"],
                    "Officer": a["assigned_officer"] or "Not assigned",
                    "Due Date": str(a["due_date"]) if a["due_date"] else "Not specified",
                    "Status": _status_label(a["status"])
                }
                for a in shown
            ])

            st.dataframe(tasks_df, hide_index=True, width="stretch")

            st.download_button(
                "Export list (CSV)",
                data=tasks_df.to_csv(index=False).encode("utf-8"),
                file_name="department_assignments.csv",
                mime="text/csv"
            )

        else:

            st.info("No assignments match your filters.")

    # ---------------------------------------------
    # EVIDENCE
    # ---------------------------------------------

    with evidence_tab:

        if not evidence_records:

            st.info("No evidence has been submitted yet.")

        else:

            def evidence_count(name):
                return sum(
                    1 for r in evidence_records
                    if (r["evidence_status"] or "SUBMITTED") == name
                )

            e1, e2, e3 = st.columns(3)

            kpi(e1, "Waiting for review", evidence_count("SUBMITTED"))
            kpi(e2, "Approved", evidence_count("APPROVED"))
            kpi(e3, "Rejected", evidence_count("REJECTED"))

            district_by_assignment = {
                a["assignment_id"]: a["district_name"] for a in assignments
            }

            filter_options = {
                "All": None,
                "Waiting for review": "SUBMITTED",
                "Approved": "APPROVED",
                "Rejected": "REJECTED"
            }

            chosen_filter = st.selectbox(
                "Show",
                list(filter_options.keys()),
                key="dept_evidence_filter"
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

            if records:

                st.dataframe(
                    pd.DataFrame([
                        {
                            "Task": r["action_description"],
                            "District": district_by_assignment.get(
                                r["assignment_id"], "-"
                            ),
                            "Officer": r["uploaded_by"],
                            "Status": _evidence_label(r["evidence_status"]),
                            "Review Remarks": r["review_remarks"] or "-"
                        }
                        for r in records
                    ]),
                    hide_index=True,
                    width="stretch"
                )

            else:

                st.info("No evidence in this list.")


def show_dashboard(user):

    role = user["role_name"]

    if role not in (
        "State Administrator",
        "Department Officer",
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

        state_admin_dashboard(user)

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

    elif role == "Department Officer":

        st.title(f"Welcome, {user['full_name']}")

        department_officer_dashboard(user)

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
                "Task Assignments",
                "Alerts",
                "Audit Log"
            ]

            if "nav_page" not in st.session_state:
                st.session_state.nav_page = "Dashboard"

            alert_count = _unread_count(user["user_id"])

            for nav_number, nav_name in enumerate(nav_items):

                if st.button(
                    (
                        f"Alerts ({alert_count})"
                        if nav_name == "Alerts" and alert_count
                        else nav_name
                    ),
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



    run_deadline_checks()

    render_notification_bell(user)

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
    # ALERTS PAGE
    # ---------------------------------------------
    elif (
        user["role_name"] == "State Administrator"
        and selected_page == "Alerts"
    ):
        alerts_page(user)

    # ---------------------------------------------
    # AUDIT LOG PAGE
    # ---------------------------------------------
    elif (
        user["role_name"] == "State Administrator"
        and selected_page == "Audit Log"
    ):
        audit_log_page(user)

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