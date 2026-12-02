"""Colours, CSS and the page header, sidebar brand and login banner."""

import html as _html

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
.stDeployButton, [data-testid="stAppDeployButton"] {{ display:none !important; }}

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
        chip = f'<div class="user">Welcome, {_html.escape(str(user["full_name"]))}</div>'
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
