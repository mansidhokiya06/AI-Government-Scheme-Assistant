try:
    from fpdf import FPDF
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False
import os
import requests
import streamlit as st
import pandas as pd
import logging
import textwrap

from datetime import datetime


# --- FIX: Render indented HTML correctly in Streamlit ---
_original_st_markdown = st.markdown

def _safe_markdown(body, *args, **kwargs):
    if kwargs.get("unsafe_allow_html", False) and isinstance(body, str):
        # Remove Python indentation
        body = textwrap.dedent(body)
        # Remove blank lines so markdown doesn't break HTML into code blocks
        body = "\n".join(line for line in body.splitlines() if line.strip() != "")
    return _original_st_markdown(body, *args, **kwargs)

st.markdown = _safe_markdown
# ---------------------------------------------------------
# --- HIDE THE NOISY STREAMLIT WARNING ---
class FilterScriptRunContext(logging.Filter):
    def filter(self, record):
        return "missing ScriptRunContext" not in record.getMessage()

logging.getLogger().addFilter(FilterScriptRunContext())
logging.getLogger("streamlit").addFilter(FilterScriptRunContext())
# ----------------------------------------



st.set_page_config(
    page_title="AI Government Scheme Assistant",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded"
)


API_BASE = os.getenv("API_BASE", "http://127.0.0.1:8000")
CATEGORY_OPTIONS = ["General", "OBC", "SC", "ST", "EWS", "Minority", "Other"]

EDUCATION_OPTIONS = [
    "Below 10th", "10th Pass", "12th Pass",
    "Diploma", "Graduate", "Post Graduate", "Other"
]

EMPLOYMENT_OPTIONS = [
    "Student", "Unemployed", "Self Employed", "Private Job",
    "Government Job", "Farmer", "Daily Wage Worker", "Other"
]


def option_index(options, value):
    try:
        return options.index(value) if value in options else 0
    except Exception:
        return 0

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
    --primary: #4f6df5;
    --primary-dark: #3550d1;
    --secondary: #7c3aed;
    --success: #16a34a;
    --warning: #d97706;
    --danger: #dc2626;
    --text: #111827;
    --muted: #667085;
    --border: rgba(17, 24, 39, 0.08);
}

html, body {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    background: #f6f8ff;
    color: var(--text);
}

.block-container {
    padding-top: 28px;
    padding-bottom: 45px;
    animation: pageEnter 0.45s ease;
}

@keyframes pageEnter {
    from { opacity: 0; transform: translateY(10px); }
    to { opacity: 1; transform: translateY(0); }
}

.fade-up { animation: fadeUp 0.55s ease both; }
.fade-in { animation: fadeIn 0.5s ease both; }
.slide-left { animation: slideLeft 0.45s ease both; }

@keyframes fadeUp {
    from { opacity: 0; transform: translateY(18px); }
    to { opacity: 1; transform: translateY(0); }
}

@keyframes fadeIn {
    from { opacity: 0; }
    to { opacity: 1; }
}

@keyframes slideLeft {
    from { opacity: 0; transform: translateX(18px); }
    to { opacity: 1; transform: translateX(0); }
}

.hero {
    background: linear-gradient(-45deg, #1d4ed8, #4f46e5, #7c3aed, #2563eb);
    background-size: 400% 400%;
    animation: gradientMove 12s ease infinite;
    color: white;
    border-radius: 28px;
    padding: 40px;
    margin-bottom: 22px;
    position: relative;
    overflow: hidden;
    box-shadow: 0 18px 45px rgba(79, 109, 245, 0.25);
}

@keyframes gradientMove {
    0% { background-position: 0% 50%; }
    50% { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
}

.hero:before {
    content: "";
    position: absolute;
    width: 240px;
    height: 240px;
    background: rgba(255,255,255,0.14);
    border-radius: 50%;
    top: -80px;
    right: -40px;
    animation: float 6s ease-in-out infinite;
}

.hero:after {
    content: "";
    position: absolute;
    width: 160px;
    height: 160px;
    background: rgba(255,255,255,0.12);
    border-radius: 50%;
    bottom: -60px;
    left: 10%;
    animation: float 8s ease-in-out infinite;
}

@keyframes float {
    0%, 100% { transform: translateY(0px); }
    50% { transform: translateY(-18px); }
}

.hero h1 { margin: 0; font-size: 2.35rem; font-weight: 900; letter-spacing: -0.03em; }
.hero p { margin-top: 10px; font-size: 1.03rem; opacity: 0.96; max-width: 850px; line-height: 1.65; }

.trust-row { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 18px; }
.trust-pill {
    display: inline-flex; align-items: center; gap: 7px; padding: 8px 12px;
    border-radius: 999px; background: rgba(255,255,255,0.16);
    border: 1px solid rgba(255,255,255,0.22); font-size: 13px; font-weight: 700;
}

.glass {
    background: rgba(255, 255, 255, 0.88); backdrop-filter: blur(12px);
    border: 1px solid rgba(255, 255, 255, 0.65); border-radius: 22px;
    box-shadow: 0 10px 30px rgba(17, 24, 39, 0.06);
}

.scheme-card { padding: 22px; margin-bottom: 14px; transition: transform 0.25s ease, box-shadow 0.25s ease; }
.scheme-card:hover { transform: translateY(-5px); box-shadow: 0 16px 35px rgba(79, 109, 245, 0.16); }

.badge {
    display: inline-block; padding: 6px 11px; border-radius: 999px;
    background: rgba(79, 109, 245, 0.12); color: var(--primary-dark);
    font-size: 12px; font-weight: 800; margin-bottom: 10px;
}

.section-title { font-size: 1.35rem; font-weight: 900; margin-top: 25px; margin-bottom: 12px; color: var(--text); letter-spacing: -0.02em; }
.page-title { font-size: 1.8rem; font-weight: 900; margin-bottom: 6px; color: var(--text); letter-spacing: -0.03em; }
.page-subtitle { color: var(--muted); margin-bottom: 18px; line-height: 1.6; }
.small { font-size: 12px; color: var(--muted); }
.divider { height: 1px; background: var(--border); margin: 18px 0; }
.flex-between { display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; }

.stButton > button, .stFormSubmitButton > button {
    border-radius: 13px; font-weight: 700;
    transition: transform 0.18s ease, box-shadow 0.18s ease, opacity 0.18s ease;
}
.stButton > button:hover, .stFormSubmitButton > button:hover {
    transform: translateY(-2px); box-shadow: 0 10px 22px rgba(79, 109, 245, 0.18);
}
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {
    background: linear-gradient(135deg, var(--primary), var(--secondary)); color: white; border: none;
}

[data-testid="stMetric"] {
    background: rgba(255,255,255,0.88); backdrop-filter: blur(12px);
    border: 1px solid rgba(255,255,255,0.65); border-radius: 22px;
    box-shadow: 0 10px 30px rgba(17,24,39,0.06); padding: 16px;
    transition: transform 0.25s ease, box-shadow 0.25s ease; animation: fadeUp 0.5s ease both;
}
[data-testid="stMetric"]:hover { transform: translateY(-4px); box-shadow: 0 16px 35px rgba(79,109,245,0.16); }

[data-testid="stSidebar"] { background: rgba(255,255,255,0.94); }
.sidebar-logo {
    text-align: center; padding: 16px; border-radius: 20px;
    background: linear-gradient(135deg, rgba(79,109,245,0.12), rgba(124,58,237,0.12));
    font-weight: 900; font-size: 15px;
}
.sidebar-footer { margin-top: 18px; font-size: 12px; color: var(--muted); text-align: center; line-height: 1.6; }

.status-badge { display: inline-block; padding: 7px 12px; border-radius: 999px; font-size: 12px; font-weight: 800; }
.status-submitted { background: rgba(79,109,245,0.12); color: #3550d1; }
.status-review { background: rgba(217,119,6,0.14); color: #92400e; }
.status-approved { background: rgba(22,163,74,0.14); color: #166534; }
.status-rejected { background: rgba(220,38,38,0.14); color: #991b1b; }

.stTabs [data-baseweb="tab-list"] { gap: 8px; background: rgba(255,255,255,0.82); border-radius: 16px; padding: 6px; }
.stTabs [data-baseweb="tab"] { border-radius: 12px; padding: 8px 14px; font-weight: 700; }
.stTabs [aria-selected="true"] { background: linear-gradient(135deg, var(--primary), var(--secondary)); color: white; }

[data-testid="stChatMessage"] { animation: fadeUp 0.35s ease; border-radius: 18px; }
[data-testid="stSpinner"] { animation: pulse 1.2s ease-in-out infinite; }

@keyframes pulse {
    0%, 100% { opacity: 0.65; }
    50% { opacity: 1; }
}

input, textarea, select { border-radius: 12px; }
button:focus-visible, input:focus-visible, textarea:focus-visible, select:focus-visible {
    outline: 3px solid #2563eb; outline-offset: 2px;
}

@media (max-width: 768px) {
    .hero { padding: 28px; }
    .hero h1 { font-size: 1.8rem; }
}

@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
        animation-duration: 0.01ms !important;
        animation-iteration-count: 1 !important;
        transition-duration: 0.01ms !important;
        scroll-behavior: auto !important;
    }
}
"""

LANDING_CSS = r"""
.landing-active { display: none; }

.landing-wrap {
    min-height: 78vh; display: flex; flex-direction: column;
    justify-content: center; align-items: center; text-align: center;
    border-radius: 34px; padding: 48px 24px;
    background: linear-gradient(-45deg, #0f172a, #1d4ed8, #4f46e5, #7c3aed);
    background-size: 400% 400%; animation: landingGradient 12s ease infinite;
    color: white; box-shadow: 0 24px 60px rgba(15, 23, 42, 0.28);
}

@keyframes landingGradient {
    0% { background-position: 0% 50%; }
    50% { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
}

.robot-stage {
    position: relative; width: 230px; height: 260px;
    margin-bottom: 24px; animation: robotFloat 3.8s ease-in-out infinite;
}

@keyframes robotFloat {
    0%, 100% { transform: translateY(0px); }
    50% { transform: translateY(-13px); }
}

.robot-shadow {
    position: absolute; bottom: 0; left: 50%; transform: translateX(-50%);
    width: 155px; height: 22px; background: rgba(15, 23, 42, 0.30);
    border-radius: 50%; filter: blur(10px); animation: robotShadow 3.8s ease-in-out infinite;
}

@keyframes robotShadow {
    0%, 100% { width: 155px; opacity: 0.40; }
    50% { width: 120px; opacity: 0.75; }
}

.antenna {
    position: absolute; top: 0; left: 50%; transform: translateX(-50%);
    width: 6px; height: 36px; background: #cbd5e1; border-radius: 999px; z-index: 1;
}

.antenna-tip {
    position: absolute; top: -10px; left: 50%; transform: translateX(-50%);
    width: 16px; height: 16px; border-radius: 50%; background: #f59e0b;
    box-shadow: 0 0 18px rgba(245, 158, 11, 0.85); animation: antennaPulse 1.5s infinite;
}

@keyframes antennaPulse {
    0%, 100% { transform: translateX(-50%) scale(1); opacity: 1; }
    50% { transform: translateX(-50%) scale(1.25); opacity: 0.75; }
}

.robot-head {
    position: absolute; top: 34px; left: 50%; transform: translateX(-50%);
    width: 152px; height: 110px; background: linear-gradient(180deg, #f8fafc, #dbeafe);
    border-radius: 30px; box-shadow: 0 18px 35px rgba(15, 23, 42, 0.22); z-index: 2;
}

.robot-eye {
    position: absolute; top: 38px; width: 26px; height: 34px; border-radius: 16px;
    background: #0ea5e9; box-shadow: 0 0 18px rgba(14, 165, 233, 0.75);
    transform-origin: center; animation: robotBlink 3.6s infinite;
}
.robot-eye.left { left: 34px; }
.robot-eye.right { right: 34px; }

@keyframes robotBlink {
    0%, 86%, 100% { transform: scaleY(1); opacity: 1; }
    90% { transform: scaleY(0.08); opacity: 0.85; }
    94% { transform: scaleY(1); opacity: 1; }
}

.robot-mouth {
    position: absolute; bottom: 20px; left: 50%; transform: translateX(-50%);
    width: 52px; height: 10px; border-radius: 999px; background: #94a3b8;
    animation: robotMouth 2.8s ease-in-out infinite;
}

@keyframes robotMouth {
    0%, 100% { width: 52px; opacity: 0.9; }
    50% { width: 64px; opacity: 1; }
}

.robot-body {
    position: absolute; top: 150px; left: 50%; transform: translateX(-50%);
    width: 116px; height: 78px; background: linear-gradient(180deg, #eff6ff, #bfdbfe);
    border-radius: 24px; box-shadow: 0 16px 30px rgba(15, 23, 42, 0.18); z-index: 1;
}

.robot-panel {
    position: absolute; top: 18px; left: 50%; transform: translateX(-50%);
    width: 62px; height: 30px; border-radius: 12px;
    background: rgba(79, 109, 245, 0.16); border: 1px solid rgba(79, 109, 245, 0.18);
    display: flex; align-items: center; justify-content: center; gap: 5px;
}

.robot-dot {
    width: 7px; height: 7px; border-radius: 50%; background: #4f6df5;
    animation: robotDot 1.8s infinite;
}
.robot-dot:nth-child(2) { animation-delay: 0.25s; }
.robot-dot:nth-child(3) { animation-delay: 0.5s; }

@keyframes robotDot {
    0%, 100% { opacity: 0.35; transform: scale(0.8); }
    50% { opacity: 1; transform: scale(1.15); }
}

.robot-ear {
    position: absolute; top: 66px; width: 16px; height: 42px;
    background: #93c5fd; border-radius: 999px;
    box-shadow: 0 10px 22px rgba(15, 23, 42, 0.16); z-index: 1;
}
.robot-ear.left { left: 18px; }
.robot-ear.right { right: 18px; }

.robot-arm {
    position: absolute; top: 162px; width: 16px; height: 56px;
    background: #bfdbfe; border-radius: 999px; z-index: 0;
}
.robot-arm.left { left: 26px; animation: robotWave 2.3s ease-in-out infinite; }
.robot-arm.right { right: 26px; transform: rotate(-14deg); }

@keyframes robotWave {
    0%, 100% { transform: rotate(12deg); }
    50% { transform: rotate(26deg); }
}

.landing-title { font-size: 2.7rem; font-weight: 950; letter-spacing: -0.04em; margin: 0; }
.landing-sub {
    max-width: 760px; margin: 12px auto 0; color: rgba(255, 255, 255, 0.88);
    line-height: 1.7; font-size: 1.06rem;
}

.landing-wrap .trust-row { display: flex; flex-wrap: wrap; gap: 10px; justify-content: center; margin-top: 18px; }
.landing-wrap .trust-pill {
    display: inline-flex; align-items: center; gap: 7px; padding: 8px 12px;
    border-radius: 999px; background: rgba(255, 255, 255, 0.16);
    border: 1px solid rgba(255, 255, 255, 0.22); font-size: 13px; font-weight: 700; color: white;
}

div[data-testid="stVerticalBlock"]:has(.landing-active) .stButton > button,
div[data-testid="stAppViewContainer"]:has(.landing-active) .stButton > button {
    width: 100%; min-height: 56px; border-radius: 999px; font-size: 1.05rem; font-weight: 900;
    background: linear-gradient(135deg, #ffffff, #eef2ff); color: #1e1b4b;
    border: 1px solid rgba(255, 255, 255, 0.55);
    box-shadow: 0 18px 40px rgba(15, 23, 42, 0.25); animation: ctaPulse 2.2s infinite;
}

div[data-testid="stVerticalBlock"]:has(.landing-active) .stButton > button:hover,
div[data-testid="stAppViewContainer"]:has(.landing-active) .stButton > button:hover {
    transform: translateY(-3px) scale(1.02);
}

@keyframes ctaPulse {
    0%, 100% { box-shadow: 0 0 0 0 rgba(255, 255, 255, 0.24); }
    50% { box-shadow: 0 0 0 14px rgba(255, 255, 255, 0.08); }
}

@media (max-width: 768px) {
    .landing-title { font-size: 2rem; }
    .landing-sub { font-size: 0.98rem; }
    .robot-stage { zoom: 0.88; }
}

@media (prefers-reduced-motion: reduce) {
    .landing-wrap, .robot-stage, .robot-eye, .robot-mouth, .robot-arm.left, .robot-dot, .antenna-tip {
        animation: none !important;
    }
}
"""

st.markdown("<style>" + CSS + LANDING_CSS + "</style>", unsafe_allow_html=True)

UI_UPDATE_CSS = """
::-webkit-scrollbar {
    width: 10px;
    height: 10px;
}

::-webkit-scrollbar-track {
    background: transparent;
}
::-webkit-scrollbar-thumb {
    background: linear-gradient(180deg, #4f6df5, #7c3aed);
    border-radius: 999px;
}

section[data-testid="stSidebar"] {
    border-right: 1px solid rgba(17, 24, 39, 0.06);
}

.side-logo {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 14px;
    border-radius: 18px;
    background: linear-gradient(135deg, #4f6df5, #7c3aed);
    color: white;
    box-shadow: 0 12px 26px rgba(79, 109, 245, 0.35);
    animation: fadeUp 0.5s ease both;
}
.side-logo-icon {
    font-size: 26px;
}
.side-logo-text {
    font-weight: 800;
    font-size: 14px;
    line-height: 1.25;
}
.side-logo-text span {
    display: block;
    font-size: 10px;
    font-weight: 700;
    opacity: 0.85;
    letter-spacing: 1px;
    text-transform: uppercase;
}

.user-chip {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 10px 12px;
    border-radius: 16px;
    background: rgba(79, 109, 245, 0.08);
    border: 1px solid rgba(79, 109, 245, 0.15);
    margin: 14px 0 4px;
}
.user-avatar {
    width: 38px;
    height: 38px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 800;
    color: white;
    background: linear-gradient(135deg, #4f6df5, #7c3aed);
}
.user-meta {
    display: flex;
    flex-direction: column;
    line-height: 1.25;
}
.user-meta span {
    font-size: 11px;
    color: #667085;
}
.online-dot {
    margin-left: auto;
    width: 9px;
    height: 9px;
    border-radius: 50%;
    background: #22c55e;
    box-shadow: 0 0 0 3px rgba(34, 197, 94, 0.2);
    animation: pulse 1.6s infinite;
}

.nav-label {
    font-size: 10.5px;
    font-weight: 800;
    color: #667085;
    letter-spacing: 1.4px;
    margin: 16px 4px 6px;
}

section[data-testid="stSidebar"] .stButton {
    margin-bottom: 4px;
}
section[data-testid="stSidebar"] .stButton > button {
    justify-content: flex-start;
    background: transparent;
    border: none;
    color: #334155;
    font-weight: 600;
    padding: 10px 14px;
    box-shadow: none;
}
section[data-testid="stSidebar"] .stButton > button:hover {
    background: rgba(79, 109, 245, 0.10);
    transform: none;
    box-shadow: none;
}
section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #4f6df5, #7c3aed);
    color: white;
    box-shadow: 0 8px 20px rgba(79, 109, 245, 0.35);
}
section[data-testid="stSidebar"] .stButton > button[kind="primary"]:hover {
    background: linear-gradient(135deg, #3550d1, #6d28d9);
}

.topbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    margin-bottom: 18px;
    animation: fadeUp 0.45s ease both;
}
.pill {
    display: inline-block;
    padding: 7px 12px;
    border-radius: 999px;
    background: white;
    box-shadow: 0 6px 16px rgba(17, 24, 39, 0.06);
    font-size: 12px;
    font-weight: 700;
    color: #334155;
    margin-left: 8px;
}
"""

st.markdown("<style>" + UI_UPDATE_CSS + "</style>", unsafe_allow_html=True)
POLISH_CSS = """
[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input,
[data-testid="stTextArea"] textarea {
    border-radius: 14px;
    border: 1.5px solid rgba(17, 24, 39, 0.10);
    transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

[data-testid="stTextInput"] input:focus,
[data-testid="stNumberInput"] input:focus,
[data-testid="stTextArea"] textarea:focus {
    border-color: #4f6df5;
    box-shadow: 0 0 0 4px rgba(79, 109, 245, 0.15);
}

[data-testid="stExpander"] {
    background: rgba(255, 255, 255, 0.92);
    border-radius: 16px;
    border: 1px solid rgba(17, 24, 39, 0.06);
    box-shadow: 0 6px 18px rgba(17, 24, 39, 0.05);
}

[data-testid="stChatInput"] {
    border-radius: 999px;
}

[data-testid="stDataFrame"] {
    border-radius: 16px;
    overflow: hidden;
}

[data-testid="stSelectbox"] svg {
    color: #4f6df5;
}
"""

st.markdown("<style>" + POLISH_CSS + "</style>", unsafe_allow_html=True)
from pathlib import Path

_typing_css = Path(__file__).parent / "typing.css"
if _typing_css.exists():
    st.markdown("<style>" + _typing_css.read_text(encoding="utf-8") + "</style>", unsafe_allow_html=True)


_sidebar_css = Path(__file__).parent / "sidebar_pro.css"
if _sidebar_css.exists():
    st.markdown("<style>" + _sidebar_css.read_text(encoding="utf-8") + "</style>", unsafe_allow_html=True)
if "chat" not in st.session_state:
    st.session_state.chat = []

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    
if "started" not in st.session_state:
    st.session_state.started = False

if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = False


def api_request(method, path, payload=None, params=None, auth=True):
    url = f"{API_BASE}{path}"

    headers = {
        "Content-Type": "application/json"
    }

    token = st.session_state.get("token")

    if auth and token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        response = requests.request(
            method=method,
            url=url,
            json=payload,
            params=params,
            headers=headers,
            timeout=120
        )

        if response.status_code == 401 and st.session_state.get("logged_in"):
            st.session_state.clear()
            st.rerun()

        if response.status_code >= 400:
            try:
                detail = response.json().get("detail", response.text)
            except Exception:
                detail = response.text

            st.error(detail)
            return None

        return response.json()

    except requests.exceptions.ConnectionError:
        st.error("Backend is not reachable. Start FastAPI with: `uvicorn main:app --reload`")
        return None
    except Exception as error:
        st.error(f"Request failed: {error}")
        return None


def set_auth(data):
    st.session_state.started = True
    st.session_state.token = data.get("access_token")
    st.session_state.user = data.get("user")
    st.session_state.logged_in = True
    st.session_state.nav = "🏠 Home"
    st.session_state.chat = []


def get_filters():
    data = api_request("GET", "/meta/filters", auth=False)
    return data or {"categories": [], "states": []}


def status_class(status):
    status = status or "Submitted"

    mapping = {
        "Submitted": "status-submitted",
        "Under Review": "status-review",
        "Approved": "status-approved",
        "Rejected": "status-rejected",
        "Withdrawn": "status-withdrawn"
    }

    return mapping.get(status, "status-submitted")
def is_admin_user():
    return st.session_state.get("user", {}).get("role") == "admin"


def scheme_card_html(scheme):
    title = scheme.get("title", "Scheme")
    category = scheme.get("category", "General")
    department = scheme.get("department", "")
    state = scheme.get("state", "")
    description = (scheme.get("description") or "")[:170]

    return f"""
    <div class="glass scheme-card fade-up">
        <div class="flex-between">
            <div>
                <div class="badge">{category}</div>
                <h3 style="margin:0; font-weight:900; letter-spacing:-0.02em;">{title}</h3>
                <p style="margin:10px 0; color:#475467; line-height:1.6;">{description}...</p>
                <div class="small">🏢 {department} • 📍 {state}</div>
            </div>
        </div>
    </div>
    """


def application_card_html(item):
    status = item.get("status", "Submitted")
    created = str(item.get("created_at", "")).replace("T", " ")[:16]
    remarks = item.get("remarks") or "No remarks available."
    scheme_title = item.get("scheme_title", "Scheme")

    return f"""
    <div class="glass scheme-card fade-up">
        <div class="flex-between">
            <div>
                <h3 style="margin:0; font-weight:900; letter-spacing:-0.02em;">{scheme_title}</h3>
                <div class="small" style="margin-top:6px;">Submitted: {created}</div>
            </div>
            <span class="status-badge {status_class(status)}">{status}</span>
        </div>

        <div style="margin-top:12px; color:#475467; line-height:1.6;">
            {remarks}
        </div>
    </div>
    """

def render_landing_page():
    # This hidden div helps CSS target the landing page buttons
    st.markdown('<div class="landing-active"></div>', unsafe_allow_html=True)

    # The actual HTML for the robot and text
    html_content = """
    <div class="landing-wrap fade-up">
        <div class="robot-stage" aria-hidden="true">
            <div class="robot-shadow"></div>

            <div class="antenna">
                <div class="antenna-tip"></div>
            </div>

            <div class="robot-ear left"></div>
            <div class="robot-ear right"></div>

            <div class="robot-head">
                <div class="robot-eye left"></div>
                <div class="robot-eye right"></div>
                <div class="robot-mouth"></div>
            </div>

            <div class="robot-body">
                <div class="robot-panel">
                    <span class="robot-dot"></span>
                    <span class="robot-dot"></span>
                    <span class="robot-dot"></span>
                </div>
            </div>

            <div class="robot-arm left"></div>
            <div class="robot-arm right"></div>
        </div>

        <h1 class="landing-title">AI Government Scheme Assistant</h1>

        <p class="landing-sub">
            Your intelligent assistant for discovering government schemes,
            checking eligibility, preparing documents, applying online,
            and tracking application status.
        </p>

        <div class="trust-row">
            <span class="trust-pill">🤖 AI Guidance</span>
            <span class="trust-pill">🔒 Secure Access</span>
            <span class="trust-pill">📊 Scheme Discovery</span>
            <span class="trust-pill">✅ Eligibility Check</span>
            <span class="trust-pill">📄 Application Tracking</span>
        </div>
    </div>
    """
    
    # CRITICAL: unsafe_allow_html=True MUST be here, otherwise it shows raw text!
    st.markdown(html_content, unsafe_allow_html=True)

    st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 1, 1])

    with col2:
        if st.button(
            "🚀 Get Started",
            key="get_started_button",
            use_container_width=True,
            type="primary"
        ):
            st.session_state.started = True
            st.toast("Welcome to AI Scheme Assistant", icon="🤖")
            st.rerun()

    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

    st.markdown(
        """
        <div class="small" style="text-align:center;">
            Click Get Started to continue to login or registration.
        </div>
        """,
        unsafe_allow_html=True
    )
def render_auth_page():
    back_col, _ = st.columns([1, 6])
    with back_col:
        if st.button("← Back", key="back_to_landing", use_container_width=True):
            st.session_state.started = False
            st.rerun()

    st.markdown(
        """
        <div class="hero">
            <h1>🏛️ AI Government Scheme Assistant</h1>
            <p>
                A premium, trustworthy digital assistant helping citizens discover government schemes,
                check eligibility, prepare documents, submit applications, and track status using open-source AI.
            </p>

            <div class="trust-row">
                <span class="trust-pill">🔒 Secure authentication</span>
                <span class="trust-pill">🤖 Local open-source AI</span>
                <span class="trust-pill">📊 Transparent application tracking</span>
                <span class="trust-pill">✅ Official verification recommended</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    left, center, right = st.columns([1, 2, 1])

    with center:
            tab_login, tab_register, tab_forgot = st.tabs(["🔐 Login",
            "👤 Register",
            "🔄 Forgot Password"])
    with tab_forgot:
        with st.form("forgot_form"):
            f_username = st.text_input("Username", placeholder="Enter your username")
            f_email = st.text_input("Registered Email", placeholder="Email you used at registration")
            f_new = st.text_input("New Password", type="password", placeholder="Minimum 6 characters")
            f_confirm = st.text_input("Confirm New Password", type="password", placeholder="Re-enter new password")

            forgot_submitted = st.form_submit_button(
                "🔄 Reset Password",
                type="primary",
                use_container_width=True
            )

            if forgot_submitted:
                if not f_username or not f_email or not f_new:
                    st.warning("Please fill all fields.")
                elif f_new != f_confirm:
                    st.error("New passwords do not match.")
                elif len(f_new) < 6:
                    st.error("Password must be at least 6 characters.")
                else:
                    data = api_request(
                        "POST",
                        "/forgot-password",
                        {
                            "username": f_username,
                            "email": f_email,
                            "new_password": f_new
                        },
                        auth=False
                    )

                    if data:
                        st.success("Password reset successfully! Please login with your new password.")

        with tab_login:
            with st.form("login_form"):
                st.subheader("Citizen / Admin Login")

                identifier = st.text_input(
                    "Username or Email",
                    placeholder="Enter your username or email"
                )

                password = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Enter your password"
                )

                submitted = st.form_submit_button(
                    "Sign In",
                    use_container_width=True,
                    type="primary"
                )

                if submitted:
                    if not identifier or not password:
                        st.warning("Please enter username/email and password.")
                    else:
                        data = api_request(
                            "POST",
                            "/login",
                            {
                                "username": identifier,
                                "password": password
                            },
                            auth=False
                        )

                        if data:
                            set_auth(data)
                            st.toast("Login successful", icon="✅")
                            st.rerun()

        with tab_register:
            with st.form("register_form"):
                st.subheader("Create Citizen Account")

                username = st.text_input(
                    "Username",
                    placeholder="Choose a username"
                )

                email = st.text_input(
                    "Email",
                    placeholder="Enter your email"
                )

                password = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Minimum 6 characters"
                )

                confirm_password = st.text_input(
                    "Confirm Password",
                    type="password",
                    placeholder="Re-enter password"
                )

                submitted = st.form_submit_button(
                    "Create Account",
                    use_container_width=True,
                    type="primary"
                )

                if submitted:
                    if not username or not email or not password:
                        st.warning("All fields are required.")
                    elif password != confirm_password:
                        st.error("Passwords do not match.")
                    elif len(password) < 6:
                        st.warning("Password must be at least 6 characters.")
                    else:
                        data = api_request(
                            "POST",
                            "/register",
                            {
                                "username": username,
                                "email": email,
                                "password": password
                            },
                            auth=False
                        )

                        if data:
                            set_auth(data)
                            st.toast("Account created successfully", icon="✅")
                            st.rerun()

       


def page_home():
    user = st.session_state.get("user", {})
    stats = api_request("GET", "/stats/public", auth=False) or {}

    st.markdown(
        f"""
        <div class="hero">
            <h1>Welcome, {user.get('username', 'Citizen')}</h1>
            <p>
                Ask the AI assistant about schemes, check your eligibility, explore benefits,
                apply online, and track your application status from one secure dashboard.
            </p>

            <div class="trust-row">
                <span class="trust-pill">🏛️ Government-style service</span>
                <span class="trust-pill">🤖 AI-powered guidance</span>
                <span class="trust-pill">🔎 Verified scheme database</span>
                <span class="trust-pill">📄 Application tracking</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Schemes", stats.get("scheme_count", 0))
    col2.metric("Categories", stats.get("category_count", 0))
    col3.metric("Assistant Status", "Online")

    # ---------- PERSONAL USER DASHBOARD (citizens only) ----------
    if not is_admin_user():
        my_apps = api_request("GET", "/applications/me") or []
        saved = api_request("GET", "/saved") or []
        unread_data = api_request("GET", "/notifications/unread-count") or {}
        profile = api_request("GET", "/profile") or {}

        approved = sum(1 for a in my_apps if a.get("status") == "Approved")

        st.markdown('<div class="section-title">📊 My Dashboard</div>', unsafe_allow_html=True)

        d1, d2, d3, d4 = st.columns(4)
        d1.metric("My Applications", len(my_apps))
        d2.metric("Approved", approved)
        d3.metric("Saved Schemes", len(saved))
        d4.metric("Unread Alerts", unread_data.get("unread", 0))

        profile_done = bool(
            profile.get("employment") or profile.get("education") or profile.get("age")
        )

        c1, c2 = st.columns([2, 1])

        with c1:
            st.markdown('<div class="section-title">🕘 Recent Applications</div>', unsafe_allow_html=True)

            if my_apps:
                for app_item in my_apps[:3]:
                    st.markdown(application_card_html(app_item), unsafe_allow_html=True)
            else:
                st.info("No applications yet. Explore schemes and apply!")

        with c2:
            st.markdown('<div class="section-title">👤 Profile Status</div>', unsafe_allow_html=True)

            if not profile_done:
                st.markdown(
                    """
                    <div class="glass scheme-card" style="text-align:center;">
                        <div style="font-size:34px;"></div>
                        <div style="font-weight:800; margin-top:8px;">Profile Incomplete</div>
                        <div class="small" style="margin-top:6px;">
                            Complete your profile to unlock personal recommendations.
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                if st.button("👤 Complete Profile", type="primary", use_container_width=True):
                    st.session_state.page = "profile"
                    st.rerun()
            else:
                st.markdown(
                    """
                    <div class="glass scheme-card" style="text-align:center;">
                        <div style="font-size:34px;">✅</div>
                        <div style="font-weight:800; margin-top:8px;">Profile Complete</div>
                        <div class="small" style="margin-top:6px;">
                            You are getting personal recommendations.
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                if st.button("🎯 See For You", use_container_width=True):
                    st.session_state.page = "foryou"
                    st.rerun()

    # ---------- QUICK ACTIONS ----------
    st.markdown('<div class="section-title">Quick Actions</div>', unsafe_allow_html=True)

    if is_admin_user():
        actions = [
            ("🛠️", "Admin Dashboard", "admin"),
            ("📢", "Broadcast", "broadcast"),
            ("🤖", "AI Logs", "ailogs"),
            ("🔎", "Scheme Explorer", "explorer")
        ]
    else:
        actions = [
            ("🤖", "AI Assistant", "ai"),
            ("🔎", "Scheme Explorer", "explorer"),
            ("✅", "Eligibility Checker", "eligibility"),
            ("📄", "My Applications", "apps")
        ]

    cols = st.columns(len(actions))

    for index, (icon, label, page_id) in enumerate(actions):
        with cols[index]:
            st.markdown(
                f"""
                <div class="glass scheme-card" style="text-align:center;">
                    <div style="font-size:34px;">{icon}</div>
                    <div style="font-weight:800; margin-top:8px;">{label}</div>
                </div>
                """,
                unsafe_allow_html=True
            )

            if st.button(
                f"Open {label}",
                key=f"quick_action_{index}",
                use_container_width=True
            ):
                st.session_state.page = page_id
                st.rerun()

    featured = api_request(
        "GET",
        "/schemes",
        params={"limit": 3},
        auth=False
    ) or []

    if featured:
        st.markdown('<div class="section-title">Featured Schemes</div>', unsafe_allow_html=True)

        featured_cols = st.columns(len(featured))

        for index, scheme in enumerate(featured):
            featured_cols[index].markdown(
                scheme_card_html(scheme),
                unsafe_allow_html=True
            )

    st.markdown(
        """
        <div class="glass scheme-card fade-up">
            <b>Disclaimer</b><br/>
            This assistant provides guidance based on the scheme database and AI model.
            Always verify scheme details, deadlines, documents, and application links on official government portals.
        </div>
        """,
        unsafe_allow_html=True
    )
            
    

def page_notifications():
    st.markdown('<div class="page-title">🔔 Notifications</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="page-subtitle">Live updates about your applications and account.</div>',
        unsafe_allow_html=True
    )

    notifications = api_request("GET", "/notifications") or []

    if not notifications:
        st.info("No notifications yet. Apply to a scheme and track updates here.")
        return

    unread_exists = any(not n.get("is_read") for n in notifications)

    if unread_exists and st.button("✅ Mark all as read", type="primary"):
        api_request("POST", "/notifications/read-all")
        st.toast("All notifications marked as read", icon="✅")
        st.rerun()

    for n in notifications:
        kind = n.get("kind", "info")
        unread_class = "" if n.get("is_read") else "notif-unread"
        time_text = str(n.get("created_at", "")).replace("T", " ")[:16]

        st.markdown(
            f"""
            <div class="notif-card notif-{kind} {unread_class}">
                <b>{n.get('title', '')}</b>
                <div style="margin-top:6px; color:#475467;">{n.get('message', '')}</div>
                <div class="notif-time">🕒 {time_text}</div>
            </div>
            """,
            unsafe_allow_html=True
        )
def page_ai_logs():
    st.markdown('<div class="page-title">🤖 AI Conversation Logs</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="page-subtitle">Monitor what citizens ask the AI and how it responds.</div>',
        unsafe_allow_html=True
    )

    logs = api_request("GET", "/admin/ai-logs") or []

    if not logs:
        st.info("No AI conversations yet.")
        return

    for log in logs:
        with st.expander(f"👤 {log.get('username', '')} — {str(log.get('question', ''))[:70]}"):
            st.markdown(f"**Question:** {log.get('question', '')}")
            st.markdown(f"**AI Answer:** {log.get('answer', '')}")
            st.caption(str(log.get("created_at", "")).replace("T", " ")[:16])
def page_ai_assistant():
    st.markdown('<div class="page-title">🤖 AI Assistant</div>', unsafe_allow_html=True)
    st.markdown(
        """
        <div class="page-subtitle">
            Ask about schemes, eligibility, benefits, required documents, and application steps.
            The assistant answers using the scheme database only and recommends official verification.
        </div>
        """,
        unsafe_allow_html=True
    )

    col1, col2 = st.columns([1, 5])

    with col1:
        if st.button("🗑️ Clear Chat", use_container_width=True):
            st.session_state.chat = []
            st.rerun()

    for message in st.session_state.chat:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

            if message.get("sources"):
                st.caption("Sources: " + ", ".join(message["sources"]))

    prompt = st.chat_input("Ask about government schemes...")

    if prompt:
        st.session_state.chat.append({
            "role": "user",
            "content": prompt
        })

        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            typing = st.empty()
            typing.markdown(
                """
                <div class="typing-wrap">
                    <div class="typing-dots">
                        <span></span><span></span><span></span>
                    </div>
                    <span class="small">Assistant is thinking...</span>
                </div>
                """,
                unsafe_allow_html=True
            )

            data = api_request(
                "POST",
                "/ai/assistant",
                {"message": prompt}
            )

            typing.empty()

            if data:
                answer = data.get("answer", "No response received.")
                sources = data.get("sources", [])

                st.markdown(answer)

                if sources:
                    st.caption("Sources: " + ", ".join(sources))

                st.session_state.chat.append({
                    "role": "assistant",
                    "content": answer,
                    "sources": sources
                })
            else:
                error_message = "Sorry, the AI assistant is unavailable right now."
                st.error(error_message)

                st.session_state.chat.append({
                    "role": "assistant",
                    "content": error_message,
                    "sources": []
                })

def page_scheme_explorer():
    st.markdown('<div class="page-title">🔎 Scheme Explorer</div>', unsafe_allow_html=True)
    st.markdown(
        """
        <div class="page-subtitle">
            Search and filter schemes dynamically by category, state, department, benefits, and keywords.
        </div>
        """,
        unsafe_allow_html=True
    )

    filters = get_filters()

    with st.form("scheme_search_form"):
        query = st.text_input(
            "Search schemes",
            placeholder="Search by name, category, department, tags, benefits..."
        )

        col1, col2 = st.columns(2)

        category = col1.selectbox(
            "Category",
            ["All"] + filters.get("categories", [])
        )

        state = col2.selectbox(
            "State",
            ["All"] + filters.get("states", [])
        )

        submitted = st.form_submit_button(
            "Search Schemes",
            use_container_width=True,
            type="primary"
        )

    params = {
        "q": query,
        "category": category,
        "state": state,
        "limit": 50
    }

    schemes = api_request(
        "GET",
        "/schemes",
        params=params,
        auth=False
    ) or []

    if not schemes:
        st.info("No schemes found. Try another keyword or add schemes from Admin Dashboard.")
        return

    saved_rows = api_request("GET", "/saved") or []
    saved_ids = {(item.get("scheme") or {}).get("id") for item in saved_rows}

    for scheme in schemes:
        scheme_id = scheme.get("id")

        st.markdown(scheme_card_html(scheme), unsafe_allow_html=True)

        with st.expander("View full details"):
            st.markdown(f"**Description:** {scheme.get('description', '')}")
            st.markdown(f"**Benefits:** {scheme.get('benefits', '')}")
            st.markdown(f"**Eligibility:** {scheme.get('eligibility', '')}")
            st.markdown(f"**Documents Required:** {scheme.get('documents', '')}")
            st.markdown(f"**Department:** {scheme.get('department', '')}")
            st.markdown(f"**State:** {scheme.get('state', '')}")

            link = scheme.get("application_link", "")

            if link and link != "#":
                st.markdown(f"[Official Application Link]({link})")

            st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

            if not is_admin_user():
                b1, b2 = st.columns(2)

                if scheme_id in saved_ids:
                    if b1.button("🗑️ Unsave", key=f"save_{scheme_id}"):
                        api_request("DELETE", f"/saved/{scheme_id}")
                        st.toast("Removed from saved", icon="🗑️")
                        st.rerun()
                else:
                    if b1.button("💾 Save Scheme", key=f"save_{scheme_id}"):
                        data = api_request("POST", "/saved", {"scheme_id": scheme_id})

                        if data is not None:
                            st.toast("Scheme saved", icon="💾")
                            st.rerun()

                if b2.button("📄 Apply Now", key=f"apply_{scheme_id}", type="primary"):
                    data = api_request(
                        "POST",
                        "/applications",
                        {"scheme_id": scheme_id}
                    )

                    if data:
                        st.toast("Application submitted", icon="✅")
                        st.rerun()
            else:
                st.caption("Admin view — citizens can save and apply from their accounts.")
def page_eligibility_checker():
    st.markdown('<div class="page-title">✅ Eligibility Checker</div>', unsafe_allow_html=True)
    st.markdown(
        """
        <div class="page-subtitle">
            Enter your details and let the AI recommend suitable schemes based on the scheme database.
        </div>
        """,
        unsafe_allow_html=True
    )

    with st.form("eligibility_form"):
        col1, col2 = st.columns(2)

        age = col1.number_input(
            "Age",
            min_value=1,
            max_value=120,
            value=25,
            step=1
        )

        income = col2.number_input(
            "Annual Income",
            min_value=0,
            max_value=100000000,
            value=250000,
            step=1000
        )

        category = st.selectbox(
            "Category",
            [
                "General",
                "OBC",
                "SC",
                "ST",
                "EWS",
                "Minority",
                "Other"
            ]
        )

        state = st.text_input(
            "State",
            value="All India"
        )

        education = st.selectbox(
            "Education",
            [
                "Below 10th",
                "10th Pass",
                "12th Pass",
                "Diploma",
                "Graduate",
                "Post Graduate",
                "Other"
            ]
        )

        employment = st.selectbox(
            "Employment Status",
            [
                "Student",
                "Unemployed",
                "Self Employed",
                "Private Job",
                "Government Job",
                "Farmer",
                "Daily Wage Worker",
                "Other"
            ]
        )

        goal = st.text_area(
            "What support are you looking for?",
            placeholder="Example: scholarship for higher education, housing support, health insurance, business loan"
        )

        submitted = st.form_submit_button(
            "Check Eligibility",
            use_container_width=True,
            type="primary"
        )

        if submitted:
            payload = {
                "age": int(age),
                "annual_income": int(income),
                "category": category,
                "state": state,
                "education": education,
                "employment": employment,
                "goal": goal
            }

            with st.spinner("Checking eligibility..."):
                data = api_request(
                    "POST",
                    "/eligibility/check",
                    payload
                )

            if data:
                st.markdown(
                    '<div class="glass scheme-card fade-up">',
                    unsafe_allow_html=True
                )
                st.markdown(data.get("answer", "No result"))
                st.markdown('</div>', unsafe_allow_html=True)

                sources = data.get("sources", [])

                if sources:
                    st.caption("Possible schemes considered: " + ", ".join(sources))
def generate_receipt_pdf(application, user):
    def esc(s):
        return (
            str(s)
            .replace("\\", "\\\\")
            .replace("(", "\\(")
            .replace(")", "\\)")
        )

    content = []

    def rect(x, y, w, h, rgb):
        r, g, b = rgb
        content.append(f"{r} {g} {b} rg {x} {y} {w} {h} re f")

    def line(x1, y1, x2, y2, rgb, width=1):
        r, g, b = rgb
        content.append(f"{r} {g} {b} RG {width} w {x1} {y1} m {x2} {y2} l S")

    def text(x, y, s, size=10, bold=False, rgb=(0.07, 0.09, 0.15)):
        font = "/F2" if bold else "/F1"
        r, g, b = rgb
        content.append(f"{r} {g} {b} rg BT {font} {size} Tf {x} {y} Td ({esc(s)}) Tj ET")

    def wrap(s, width=95):
        s = str(s or "-") or "-"
        return [s[i:i + width] for i in range(0, len(s), width)]

    BLUE = (0.31, 0.43, 0.96)
    DARK = (0.07, 0.09, 0.15)
    GRAY = (0.40, 0.44, 0.52)

    rect(0, 722, 612, 70, BLUE)
    text(40, 762, "AI GOVERNMENT SCHEME ASSISTANT", 16, True, (1, 1, 1))
    text(40, 744, "Application Receipt", 10, False, (1, 1, 1))

    text(40, 690, f"Receipt No: GA-{int(application.get('id', 0)):05d}", 11, True, DARK)
    text(40, 674, f"Generated On: {datetime.now().strftime('%d %b %Y, %I:%M %p')}", 10, False, GRAY)

    text(40, 640, "CITIZEN DETAILS", 11, True, (0.21, 0.31, 0.81))
    line(40, 634, 572, 634, BLUE)
    text(40, 618, "Name", 10, True, DARK)
    text(160, 618, user.get("username", "-"), 10, False, DARK)
    text(40, 602, "Email", 10, True, DARK)
    text(160, 602, user.get("email", "-"), 10, False, DARK)
    text(40, 586, "Role", 10, True, DARK)
    text(160, 586, user.get("role", "-"), 10, False, DARK)

    text(40, 550, "APPLICATION DETAILS", 11, True, (0.21, 0.31, 0.81))
    line(40, 544, 572, 544, BLUE)

    y = 528
    fields = [
        ("Scheme", application.get("scheme_title", "-")),
        ("Status", application.get("status", "-")),
        ("Submitted", str(application.get("created_at", "")).replace("T", " ")[:16]),
        ("Updated", str(application.get("updated_at", "")).replace("T", " ")[:16]),
        ("Remarks", application.get("remarks", "") or "-"),
    ]

    for label, value in fields:
        text(40, y, label, 10, True, DARK)
        chunks = wrap(value)
        text(160, y, chunks[0], 10, False, DARK)
        for extra in chunks[1:]:
            y -= 14
            text(160, y, extra, 10, False, DARK)
        y -= 20

    line(430, 190, 572, 190, GRAY)
    text(432, 178, "Authorised Signatory (System)", 9, False, GRAY)

    text(40, 100, "This is a system-generated receipt. Always verify scheme details and", 9, False, GRAY)
    text(40, 88, "application status on the official government portal.", 9, False, GRAY)
    text(40, 60, "Powered by open-source AI | AI Government Scheme Assistant", 9, False, GRAY)

    stream = "\n".join(content).encode("latin-1", "replace")

    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
    ]

    out = bytearray(b"%PDF-1.4\n")
    offsets = []

    for index, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{index} 0 obj\n".encode() + obj + b"\nendobj\n"

    xref_pos = len(out)
    xref = f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n"
    for off in offsets:
        xref += f"{off:010d} 00000 n \n"

    trailer = (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_pos}\n%%EOF\n"
    )

    out += xref.encode() + trailer.encode()

    return bytes(out)

def page_my_applications():
    st.markdown('<div class="page-title">📄 My Applications</div>', unsafe_allow_html=True)
    st.markdown(
        """
        <div class="page-subtitle">
            Apply for schemes, track status, and download PDF receipts.
        </div>
        """,
        unsafe_allow_html=True
    )

    schemes = api_request(
        "GET",
        "/schemes",
        params={"limit": 200},
        auth=False
    ) or []

    st.subheader("Apply to a scheme")

    if not schemes:
        st.info("No schemes available yet.")
    else:
        options = {}

        for scheme in schemes:
            label = f"{scheme.get('title')} ({scheme.get('category')})"
            options[label] = scheme.get("id")

        selected = st.selectbox(
            "Select scheme",
            list(options.keys())
        )

        if st.button(
            "Submit Application",
            type="primary",
            use_container_width=True
        ):
            data = api_request(
                "POST",
                "/applications",
                {"scheme_id": options[selected]}
            )

            if data:
                st.toast("Application submitted successfully", icon="✅")
                st.rerun()

    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

    st.subheader("Application history")

    applications = api_request("GET", "/applications/me") or []

    if not applications:
        st.info("You have not submitted any applications yet.")
        return

    user = st.session_state.get("user", {})

    for application in applications:
        st.markdown(application_card_html(application), unsafe_allow_html=True)

        try:
            pdf_bytes = generate_receipt_pdf(application, user)

            st.download_button(
                "📥 Download Receipt (PDF)",
                data=pdf_bytes,
                file_name=f"receipt_application_{application.get('id')}.pdf",
                mime="application/pdf",
                key=f"receipt_{application.get('id')}"
            )
        except Exception as pdf_error:
            st.caption(f"PDF receipt unavailable: {pdf_error}")
        if application.get("status") == "Submitted" and not is_admin_user():
            if st.button("🚫 Withdraw Application", key=f"withdraw_{application.get('id')}"):
                data = api_request(
                    "POST",
                    f"/applications/{application.get('id')}/withdraw"
                )

                if data:
                    st.toast("Application withdrawn", icon="🚫")
                    st.rerun()

        st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
def page_admin():
    user = st.session_state.get("user", {})

    if user.get("role") != "admin":
        st.error("Admin access required.")
        return

    st.markdown('<div class="page-title">🛠️ Admin Dashboard</div>', unsafe_allow_html=True)
    st.markdown(
        """
        <div class="page-subtitle">
            Manage schemes, review citizen applications, approve or reject requests, and monitor analytics.
        </div>
        """,
        unsafe_allow_html=True
    )

    tab_overview, tab_schemes, tab_applications = st.tabs([
        "📊 Overview",
        "🗂️ Scheme Management",
        "📥 Application Approval"
    ])

    with tab_overview:
        stats = api_request("GET", "/admin/stats") or {}

        if not stats:
            st.info("No admin statistics available.")
        else:
            col1, col2, col3 = st.columns(3)

            col1.metric("Total Users", stats.get("total_users", 0))
            col2.metric("Total Schemes", stats.get("total_schemes", 0))
            col3.metric("Total Applications", stats.get("total_applications", 0))

            chart_col1, chart_col2 = st.columns(2)

            with chart_col1:
                st.markdown('<div class="section-title">Applications by Status</div>', unsafe_allow_html=True)

                applications_by_status = stats.get("applications_by_status", {})

                if applications_by_status:
                    application_chart = pd.DataFrame(
                        list(applications_by_status.items()),
                        columns=["Status", "Count"]
                    )

                    st.bar_chart(application_chart.set_index("Status"))
                else:
                    st.info("No application data yet.")

            with chart_col2:
                st.markdown('<div class="section-title">Schemes by Category</div>', unsafe_allow_html=True)

                schemes_by_category = stats.get("schemes_by_category", {})

                if schemes_by_category:
                    scheme_chart = pd.DataFrame(
                        list(schemes_by_category.items()),
                        columns=["Category", "Count"]
                    )

                    st.bar_chart(scheme_chart.set_index("Category"))
                else:
                    st.info("No scheme data yet.")

            recent = stats.get("recent_applications", [])

            if recent:
                st.markdown('<div class="section-title">Recent Applications</div>', unsafe_allow_html=True)
                st.dataframe(pd.DataFrame(recent), use_container_width=True)

    with tab_schemes:
        with st.expander("➕ Add New Scheme"):
            with st.form("add_scheme_form"):
                title = st.text_input("Title")
                department = st.text_input("Department")
                category = st.text_input("Category", value="General")
                state = st.text_input("State", value="All India")

                description = st.text_area("Description")
                benefits = st.text_area("Benefits")
                eligibility = st.text_area("Eligibility")
                documents = st.text_area("Documents")

                tags = st.text_input("Tags, comma separated")
                application_link = st.text_input("Application Link")

                submitted = st.form_submit_button(
                    "Create Scheme",
                    use_container_width=True,
                    type="primary"
                )

                if submitted:
                    if not title:
                        st.warning("Scheme title is required.")
                    else:
                        payload = {
                            "title": title,
                            "department": department,
                            "category": category,
                            "state": state,
                            "description": description,
                            "benefits": benefits,
                            "eligibility": eligibility,
                            "documents": documents,
                            "tags": tags,
                            "application_link": application_link
                        }

                        data = api_request("POST", "/schemes", payload)

                        if data:
                            st.toast("Scheme created successfully", icon="✅")
                            st.rerun()

        st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

        st.subheader("Edit or delete scheme")

        schemes = api_request(
            "GET",
            "/schemes",
            params={"limit": 500},
            auth=False
        ) or []

        if not schemes:
            st.info("No schemes found.")
        else:
            option_map = {}

            for scheme in schemes:
                option_map[f"{scheme.get('title')} (ID: {scheme.get('id')})"] = scheme

            selected_name = st.selectbox(
                "Select scheme",
                list(option_map.keys())
            )

            scheme = option_map[selected_name]

            with st.form("edit_scheme_form"):
                edit_title = st.text_input(
                    "Title",
                    value=scheme.get("title", ""),
                    key=f"edit_title_{scheme.get('id')}"
                )

                edit_department = st.text_input(
                    "Department",
                    value=scheme.get("department", ""),
                    key=f"edit_department_{scheme.get('id')}"
                )

                edit_category = st.text_input(
                    "Category",
                    value=scheme.get("category", ""),
                    key=f"edit_category_{scheme.get('id')}"
                )

                edit_state = st.text_input(
                    "State",
                    value=scheme.get("state", ""),
                    key=f"edit_state_{scheme.get('id')}"
                )

                edit_description = st.text_area(
                    "Description",
                    value=scheme.get("description", ""),
                    key=f"edit_description_{scheme.get('id')}"
                )

                edit_benefits = st.text_area(
                    "Benefits",
                    value=scheme.get("benefits", ""),
                    key=f"edit_benefits_{scheme.get('id')}"
                )

                edit_eligibility = st.text_area(
                    "Eligibility",
                    value=scheme.get("eligibility", ""),
                    key=f"edit_eligibility_{scheme.get('id')}"
                )

                edit_documents = st.text_area(
                    "Documents",
                    value=scheme.get("documents", ""),
                    key=f"edit_documents_{scheme.get('id')}"
                )

                edit_tags = st.text_input(
                    "Tags",
                    value=scheme.get("tags", ""),
                    key=f"edit_tags_{scheme.get('id')}"
                )

                edit_link = st.text_input(
                    "Application Link",
                    value=scheme.get("application_link", ""),
                    key=f"edit_link_{scheme.get('id')}"
                )

                submitted = st.form_submit_button(
                    "Update Scheme",
                    use_container_width=True,
                    type="primary"
                )

                if submitted:
                    payload = {
                        "title": edit_title,
                        "department": edit_department,
                        "category": edit_category,
                        "state": edit_state,
                        "description": edit_description,
                        "benefits": edit_benefits,
                        "eligibility": edit_eligibility,
                        "documents": edit_documents,
                        "tags": edit_tags,
                        "application_link": edit_link
                    }

                    data = api_request(
                        "PUT",
                        f"/schemes/{scheme.get('id')}",
                        payload
                    )

                    if data:
                        st.toast("Scheme updated successfully", icon="✅")
                        st.rerun()

            confirm_delete = st.checkbox("Confirm delete this scheme?")

            if st.button(
                "Delete Scheme",
                type="primary",
                disabled=not confirm_delete
            ):
                data = api_request("DELETE", f"/schemes/{scheme.get('id')}")

                if data:
                    st.toast("Scheme deleted", icon="🗑️")
                    st.rerun()

    with tab_applications:
        applications = api_request("GET", "/admin/applications") or []

        if not applications:
            st.info("No applications found.")
        else:
            st.markdown('<div class="section-title">All Applications</div>', unsafe_allow_html=True)
            st.dataframe(pd.DataFrame(applications), use_container_width=True)

            st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

            st.subheader("Approve / Reject Application")

            application_map = {}

            for application in applications:
                label = (
                    f"#{application.get('id')} | "
                    f"{application.get('username', '')} | "
                    f"{application.get('scheme_title', '')} | "
                    f"{application.get('status', '')}"
                )

                application_map[label] = application

            selected_application_label = st.selectbox(
                "Select application",
                list(application_map.keys())
            )

            application = application_map[selected_application_label]

            statuses = [
                "Submitted",
                "Under Review",
                "Approved",
                "Rejected"
            ]

            current_status = application.get("status", "Submitted")

            current_index = statuses.index(current_status) if current_status in statuses else 0

            with st.form("update_application_form"):
                new_status = st.selectbox(
                    "Status",
                    statuses,
                    index=current_index
                )

                remarks = st.text_area(
                    "Remarks",
                    value=application.get("remarks", "") or ""
                )

                submitted = st.form_submit_button(
                    "Update Application",
                    use_container_width=True,
                    type="primary"
                )

                if submitted:
                    data = api_request(
                        "PUT",
                        f"/applications/{application.get('id')}/status",
                        {
                            "status": new_status,
                            "remarks": remarks
                        }
                    )

                    if data:
                        st.toast("Application updated successfully", icon="✅")
                        st.rerun()

def page_for_you():
    st.markdown('<div class="page-title">🎯 Recommended For You</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="page-subtitle">Personal scheme suggestions based on your profile.</div>',
        unsafe_allow_html=True
    )

    profile = api_request("GET", "/profile") or {}

    has_profile = bool(
        profile.get("employment") or profile.get("education") or profile.get("age")
    )

    if not has_profile:
        st.info("Complete your profile to unlock personal recommendations.")

        if st.button("👤 Complete My Profile", type="primary"):
            st.session_state.page = "profile"
            st.rerun()

    recommendations = api_request("GET", "/recommendations") or []

    if recommendations:
        for scheme in recommendations:
            st.markdown(scheme_card_html(scheme), unsafe_allow_html=True)

            with st.expander("View details"):
                st.markdown(f"**Eligibility:** {scheme.get('eligibility', '')}")
                st.markdown(f"**Benefits:** {scheme.get('benefits', '')}")
                st.markdown(f"**Documents:** {scheme.get('documents', '')}")

            st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
    elif has_profile:
        st.info("No recommendations yet. Try updating your profile.")
def page_broadcast():
    st.markdown('<div class="page-title">📢 Broadcast Announcement</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="page-subtitle">Send a notification to all citizens at once.</div>',
        unsafe_allow_html=True
    )

    with st.form("broadcast_form"):
        title = st.text_input(
            "Announcement Title",
            placeholder="Example: New scholarship scheme added"
        )

        message = st.text_area(
            "Message",
            placeholder="Write the announcement details..."
        )

        submitted = st.form_submit_button(
            "📢 Send to All Citizens",
            type="primary",
            use_container_width=True
        )

        if submitted:
            if not title or not message:
                st.warning("Title and message are required.")
            else:
                data = api_request(
                    "POST",
                    "/admin/broadcast",
                    {"title": title, "message": message}
                )

                if data:
                    st.toast(f"Sent to {data.get('count', 0)} citizens", icon="📢")
                    st.rerun()


def page_saved():
    st.markdown('<div class="page-title">💾 Saved Schemes</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="page-subtitle">Your bookmarked schemes — apply anytime with one click.</div>',
        unsafe_allow_html=True
    )

    saved = api_request("GET", "/saved") or []

    if not saved:
        st.info("No saved schemes yet. Use the 💾 Save button inside Scheme Explorer.")
        return

    for item in saved:
        scheme = item.get("scheme") or {}

        st.markdown(scheme_card_html(scheme), unsafe_allow_html=True)

        c1, c2 = st.columns(2)

        if c1.button("🗑️ Remove", key=f"unsave_{scheme.get('id')}"):
            api_request("DELETE", f"/saved/{scheme.get('id')}")
            st.toast("Removed from saved", icon="🗑️")
            st.rerun()

        if c2.button("📄 Apply Now", key=f"apply_saved_{scheme.get('id')}", type="primary"):
            data = api_request(
                "POST",
                "/applications",
                {"scheme_id": scheme.get("id")}
            )

            if data:
                st.toast("Application submitted", icon="✅")
                st.rerun()

        st.markdown('<div class="divider"></div>', unsafe_allow_html=True)


def page_history():
    st.markdown('<div class="page-title">🕘 Chat History</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="page-subtitle">Your previous AI assistant conversations.</div>',
        unsafe_allow_html=True
    )

    history = api_request("GET", "/ai/history") or []

    if not history:
        st.info("No conversations yet. Ask the AI Assistant anything about schemes.")
        return

    for item in history:
        with st.expander(f"❓ {str(item.get('question', ''))[:90]}"):
            st.markdown(f"**Question:** {item.get('question', '')}")
            st.markdown(f"**Answer:** {item.get('answer', '')}")
            st.caption(str(item.get("created_at", "")).replace("T", " ")[:16])


def page_profile():
    st.markdown('<div class="page-title">👤 My Profile</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="page-subtitle">Save your details once — get one-click eligibility checks and personal suggestions.</div>',
        unsafe_allow_html=True
    )

    profile = api_request("GET", "/profile") or {}

    st.caption(
        f"Account: {profile.get('username', '')} • {profile.get('email', '')} • Role: {profile.get('role', '')}"
    )

    with st.form("profile_form"):
        c1, c2 = st.columns(2)

        age = c1.number_input(
            "Age",
            min_value=1,
            max_value=120,
            value=int(profile.get("age") or 25),
            step=1
        )

        income = c2.number_input(
            "Annual Income",
            min_value=0,
            max_value=100000000,
            value=int(profile.get("annual_income") or 250000),
            step=1000
        )

        category = st.selectbox(
            "Category",
            CATEGORY_OPTIONS,
            index=option_index(CATEGORY_OPTIONS, profile.get("category"))
        )

        state = st.text_input("State", value=profile.get("state") or "All India")

        education = st.selectbox(
            "Education",
            EDUCATION_OPTIONS,
            index=option_index(EDUCATION_OPTIONS, profile.get("education"))
        )

        employment = st.selectbox(
            "Employment Status",
            EMPLOYMENT_OPTIONS,
            index=option_index(EMPLOYMENT_OPTIONS, profile.get("employment"))
        )

        submitted = st.form_submit_button(
            "💾 Save Profile",
            use_container_width=True,
            type="primary"
        )

        if submitted:
            data = api_request(
                "PUT",
                "/profile",
                {
                    "age": int(age),
                    "annual_income": int(income),
                    "category": category,
                    "state": state,
                    "education": education,
                    "employment": employment
                }
            )

            if data:
                st.toast("Profile saved successfully", icon="✅")
                st.rerun()


def page_help():
    st.markdown('<div class="page-title">❓ Help & FAQ</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="page-subtitle">Quick answers for citizens.</div>',
        unsafe_allow_html=True
    )

    faqs = [
        (
            "How do I apply for a scheme?",
            "Open **Scheme Explorer**, choose a scheme, press **Apply Now**, and track the status under **My Applications**."
        ),
        (
            "How does the eligibility checker work?",
            "The AI compares your age, income, category, state, education and employment with scheme rules stored in the database, then suggests the best matches."
        ),
        (
            "What does 'Saved' mean?",
            "Saved schemes are your personal bookmark list so you can apply later with one click."
        ),
        (
            "Is the AI advice official?",
            "No. The assistant gives guidance only. Always verify details on the **official government portal** before applying."
        ),
        (
            "My application status says 'Under Review'. What now?",
            "An administrator is reviewing your application. You will see the final result (Approved / Rejected) with remarks in **My Applications**."
        ),
    ]

    for question, answer in faqs:
        with st.expander(question):
            st.markdown(answer)

    st.markdown(
        """
        <div class="glass scheme-card fade-up">
            <b>⚠️ Important:</b><br/>
            Scheme information shown here is for guidance. Official government portals remain the final source of truth.
        </div>
        """,
        unsafe_allow_html=True
    )
# --- APP FLOW CONTROL ---
# --- APP FLOW CONTROL ---
if st.session_state.get("logged_in", False):
    st.session_state.started = True

if "page" not in st.session_state:
    st.session_state.page = "home"

if not st.session_state.get("started", False):
    render_landing_page()
    st.stop()

if not st.session_state.get("logged_in", False):
    render_auth_page()
    st.stop()


user = st.session_state.get("user", {})
is_admin = user.get("role") == "admin"
unread = 0
unread_data = api_request("GET", "/notifications/unread-count")
if unread_data:
    unread = unread_data.get("unread", 0)

if is_admin:
    NAV_ITEMS = [
        ("home", "🏠", "Home"),
         ("ailogs", "🤖", "AI Logs"),
        ("explorer", "🔎", "Scheme Explorer"),
        ("admin", "🛠️", "Admin Dashboard"),
        ("notifications", "🔔", f"Notifications •{unread}" if unread else "Notifications"),
        ("broadcast", "📢", "Broadcast"),
        ("profile", "👤", "My Profile"),
        ("help", "❓", "Help & FAQ"),
    ]
else:
    NAV_ITEMS = [
        ("home", "🏠", "Home"),
        ("foryou", "🎯", "For You"),
        ("ai", "🤖", "AI Assistant"),
        ("explorer", "🔎", "Scheme Explorer"),
        ("eligibility", "✅", "Eligibility Checker"),
        ("apps", "📄", "My Applications"),
        ("notifications", "🔔", f"Notifications •{unread}" if unread else "Notifications"),
        ("saved", "💾", "Saved Schemes"),
        ("history", "🕘", "Chat History"),
        ("profile", "👤", "My Profile"),
        ("help", "❓", "Help & FAQ"),
    ]

CITIZEN_ONLY = {"foryou", "eligibility", "apps", "saved", "history"}
ADMIN_ONLY = {"admin", "broadcast", "ailogs"}

if is_admin and st.session_state.page in CITIZEN_ONLY:
    st.session_state.page = "home"

if not is_admin and st.session_state.page in ADMIN_ONLY:
    st.session_state.page = "home"

with st.sidebar:
    st.markdown(
        """
        <div class="side-logo">
            <div class="side-logo-icon">🏛️</div>
            <div class="side-logo-text">
                AI Scheme Assistant
                <span>Government Digital Service</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown(
        f"""
        <div class="user-chip">
            <div class="user-avatar">{user.get('username', 'u')[0].upper()}</div>
            <div class="user-meta">
                <b>{user.get('username', '')}</b>
                <span>{'Administrator' if is_admin else 'Citizen'}</span>
            </div>
            <span class="online-dot"></span>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown('<div class="nav-label">MAIN MENU</div>', unsafe_allow_html=True)

    for page_id, icon, label in NAV_ITEMS:
        is_active = st.session_state.page == page_id

        if st.button(
            f"{icon}  {label}",
            key=f"nav_{page_id}",
            use_container_width=True,
            type="primary" if is_active else "secondary"
        ):
            st.session_state.page = page_id
            st.rerun()

   
    st.markdown('<div style="height:12px"></div>', unsafe_allow_html=True)

    if st.button("🚪  Logout", key="logout_button", use_container_width=True):
        st.session_state.clear()
        st.rerun()

    st.markdown(
        """
        <div class="sidebar-footer">
            🏛️ Digital India Initiative<br/>
            Powered by open-source AI<br/>
            <span style="font-size:10px;">v2.0 • Always verify on official portals</span>
        </div>
        """,
        unsafe_allow_html=True
    )


# --- TOP BAR ---
current_label = next(
    (label for pid, icon, label in NAV_ITEMS if pid == st.session_state.page),
    "Home"
)

st.markdown(
    f"""
    <div class="topbar">
        <div style="font-weight:800; font-size:15px; color:#334155;">
            🏛️ Home / <span style="color:#3550d1;">{current_label}</span>
        </div>
        <div>
            <span class="pill">🟢 System Online</span>
            <span class="pill">🔔 {unread} new</span>
            <span class="pill">📅 {datetime.now().strftime('%d %b %Y')}</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True
)


# --- PAGE ROUTING ---
if st.session_state.page == "home":
    page_home()
elif st.session_state.page == "foryou":
    page_for_you()
elif st.session_state.page == "ai":
    page_ai_assistant()
elif st.session_state.page == "explorer":
    page_scheme_explorer()
elif st.session_state.page == "eligibility":
    page_eligibility_checker()
elif st.session_state.page == "apps":
    page_my_applications()
elif st.session_state.page == "saved":
    page_saved()
elif st.session_state.page == "history":
    page_history()
elif st.session_state.page == "profile":
    page_profile()
elif st.session_state.page == "help":
    page_help()
elif st.session_state.page == "broadcast":
    page_broadcast()
elif st.session_state.page == "ailogs":
    page_ai_logs()
elif st.session_state.page == "admin":
    page_admin()
elif st.session_state.page == "notifications":
    page_notifications()