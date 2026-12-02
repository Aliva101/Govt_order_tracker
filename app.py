"""Entry point: page setup, login, sidebar and page routing."""

import streamlit as st

from ui.theme import app_header, apply_theme
from views.login import render_login_page
from views.main_app import render_logged_in_app


st.set_page_config(
    page_title="Government Order Tracker",
    page_icon="📁",
    layout="wide",
    initial_sidebar_state="expanded"
)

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

apply_theme()

app_header()

if st.session_state.user is not None:
    render_logged_in_app()
else:
    render_login_page()
