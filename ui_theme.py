"""ui_theme.py - common look for the whole application (styling only, no logic)."""
import streamlit as st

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
[data-testid="stSidebar"] label[data-baseweb="radio"] > div:not(:has([data-testid="stMarkdownContainer"])),
[data-testid="stSidebar"] div[role="radiogroup"] label > div:first-child:not(:has([data-testid="stMarkdownContainer"])) {{ display:none !important; }}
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
button[kind^="primary"] {{ background:{BLUE} !important; border:0 !important; color:#fff !important; }}
button[kind^="primary"] p, button[kind^="primary"] div, button[kind^="primary"] span {{ color:#fff !important; }}
button[kind^="primary"]:hover {{ background:#1859BD !important; }}
.stButton > button:hover {{ border-color:{BLUE}; color:{BLUE}; }}
[data-testid="stSidebar"] .stButton > button {{ background:transparent; border:1px solid rgba(255,255,255,.35); }}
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
