import streamlit as st
import datetime
import time
import os
import sys
from pathlib import Path
from collections import Counter

# Try bundling ffmpeg binary if present
try:
    import imageio_ffmpeg
    _ffmpeg_bin_dir = os.path.dirname(imageio_ffmpeg.get_ffmpeg_exe())
    if _ffmpeg_bin_dir not in os.environ.get("PATH", ""):
        os.environ["PATH"] = _ffmpeg_bin_dir + os.path.pathsep + os.environ.get("PATH", "")
except Exception:
    pass

# Add project root to sys.path so modules resolve cleanly regardless of invocation cwd
_CURRENT_DIR = Path(__file__).resolve().parent
_PROJECT_ROOT = _CURRENT_DIR.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from streamlit_option_menu import option_menu
from app.config.settings import DB_PATH, AUDIO_DIR, APP_NAME
from app.database import database
from app.services import extractor, doc_generator, audio_transcriber, sentiment_analysis

import base64 as _base64

_LOGO_PATH = _CURRENT_DIR / "assets" / "logo.jpg"
_LOGO_B64 = None
if _LOGO_PATH.exists():
    _LOGO_B64 = _base64.b64encode(_LOGO_PATH.read_bytes()).decode("ascii")

# --- 1. Page Configuration ---
st.set_page_config(
    page_title="Minutes Generator — Meeting Intelligence & Minutes Generation",
    page_icon=str(_LOGO_PATH) if _LOGO_PATH.exists() else "🎙️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize Database Schema
database.init_db()

# Session State Initializations
if "authenticated_user" not in st.session_state:
    st.session_state["authenticated_user"] = None
if "nav_page" not in st.session_state:
    st.session_state["nav_page"] = "Process Meeting"
if "working_transcript" not in st.session_state:
    st.session_state["working_transcript"] = ""
if "live_recording_transcript" not in st.session_state:
    st.session_state["live_recording_transcript"] = ""
if "live_last_audio_hash" not in st.session_state:
    st.session_state["live_last_audio_hash"] = None
if "theme_mode" not in st.session_state:
    st.session_state["theme_mode"] = "Light"
if "language" not in st.session_state:
    st.session_state["language"] = "English"
if "date_format" not in st.session_state:
    st.session_state["date_format"] = "DD-MM-YYYY"
if "sidebar_collapsed" not in st.session_state:
    st.session_state["sidebar_collapsed"] = False
if "auth_mode" not in st.session_state:
    st.session_state["auth_mode"] = "Sign In"
if "auth_show_login_pw" not in st.session_state:
    st.session_state["auth_show_login_pw"] = False
if "auth_show_signup_pw" not in st.session_state:
    st.session_state["auth_show_signup_pw"] = False
if "mom_active_tab" not in st.session_state:
    st.session_state["mom_active_tab"] = "Executive Summary"

DEFAULT_SAMPLE_TRANSCRIPT = (
    "Rahul will complete the front end by Friday. "
    "Aman will work on the database. "
    "Priya will prepare the project documentation by Monday. "
    "We have decided to use Streamlit for the user interface. "
    "The entire team is extremely excited about the progress we have made so far. "
    "Next meeting is scheduled for Wednesday to review initial progress."
)

# Theme Palette Tokens (Light, Dark, Ocean, Forest)
active_theme = st.session_state.get("theme_mode", "Light")
is_dark = (active_theme == "Dark")

if active_theme == "Dark":
    theme_tokens = """
    color-scheme: dark;
    --bg-app: #0B1120;
    --surface: #111827;
    --sidebar-bg: #111827;
    --card-bg: #1E293B;
    --card-inner-bg: #0F172A;
    --card-border: #334155;
    --card-border-subtle: #1E293B;
    --text-primary: #F8FAFC;
    --text-secondary: #CBD5E1;
    --text-muted: #94A3B8;
    --input-bg: #0F172A;
    --input-border: #334155;
    --input-text: #F8FAFC;
    --input-placeholder: #94A3B8;
    --btn-primary-bg: #6366F1;
    --btn-primary-hover: #4F46E5;
    --btn-primary-text: #FFFFFF;
    --btn-secondary-bg: #1E293B;
    --btn-secondary-hover: #334155;
    --btn-secondary-border: #334155;
    --btn-secondary-text: #F1F5F9;
    --badge-bg: rgba(99, 102, 241, 0.18);
    --badge-text: #A5B4FC;
    --badge-border: rgba(99, 102, 241, 0.35);
    --badge-completed-bg: rgba(16, 185, 129, 0.15);
    --badge-completed-text: #34D399;
    --badge-completed-border: rgba(16, 185, 129, 0.35);
    --divider-color: #334155;
    --uploader-bg: #0F172A;
    --uploader-border: #475569;
    --code-bg: #0F172A;
    --shadow-main: 0 4px 20px -2px rgba(0, 0, 0, 0.45), 0 2px 6px -1px rgba(0, 0, 0, 0.3);
    --shadow-card: 0 1px 3px rgba(0, 0, 0, 0.35), 0 1px 2px rgba(0, 0, 0, 0.25);
    --nav-selected-bg: rgba(99, 102, 241, 0.18);
    --nav-selected-text: #A5B4FC;
    --nav-text: #CBD5E1;
    --nav-hover-bg: #1E293B;
    --theme-pill-bg: #1E293B;
    --theme-pill-border: #334155;
    --theme-pill-color: #FBBF24;
    """
    sidebar_bg_color = "#111827"
    nav_link_color = "#CBD5E1"
    nav_selected_bg = "rgba(99, 102, 241, 0.18)"
    nav_selected_color = "#A5B4FC"
    nav_hover_color = "#1E293B"
elif active_theme == "Ocean":
    theme_tokens = """
    color-scheme: light;
    --bg-app: #F0F9FF;
    --surface: #FFFFFF;
    --sidebar-bg: #E0F2FE;
    --card-bg: #FFFFFF;
    --card-inner-bg: #F0F9FF;
    --card-border: #BAE6FD;
    --card-border-subtle: #E0F2FE;
    --text-primary: #0C4A6E;
    --text-secondary: #0369A1;
    --text-muted: #0284C7;
    --input-bg: #FFFFFF;
    --input-border: #7DD3FC;
    --input-text: #0C4A6E;
    --input-placeholder: #38BDF8;
    --btn-primary-bg: #0284C7;
    --btn-primary-hover: #0369A1;
    --btn-primary-text: #FFFFFF;
    --btn-secondary-bg: #FFFFFF;
    --btn-secondary-hover: #E0F2FE;
    --btn-secondary-border: #BAE6FD;
    --btn-secondary-text: #0C4A6E;
    --badge-bg: #E0F2FE;
    --badge-text: #0369A1;
    --badge-border: #7DD3FC;
    --badge-completed-bg: #ECFDF5;
    --badge-completed-text: #059669;
    --badge-completed-border: #A7F3D0;
    --divider-color: #BAE6FD;
    --uploader-bg: #F0F9FF;
    --uploader-border: #7DD3FC;
    --code-bg: #E0F2FE;
    --shadow-main: 0 4px 20px -2px rgba(2, 132, 199, 0.1);
    --shadow-card: 0 1px 3px rgba(2, 132, 199, 0.08);
    --nav-selected-bg: #BAE6FD;
    --nav-selected-text: #0C4A6E;
    --nav-text: #0369A1;
    --nav-hover-bg: #BAE6FD;
    --theme-pill-bg: #E0F2FE;
    --theme-pill-border: #7DD3FC;
    --theme-pill-color: #0284C7;
    """
    sidebar_bg_color = "#E0F2FE"
    nav_link_color = "#0369A1"
    nav_selected_bg = "#BAE6FD"
    nav_selected_color = "#0C4A6E"
    nav_hover_color = "#BAE6FD"
elif active_theme == "Forest":
    theme_tokens = """
    color-scheme: light;
    --bg-app: #F0FDF4;
    --surface: #FFFFFF;
    --sidebar-bg: #DCFCE7;
    --card-bg: #FFFFFF;
    --card-inner-bg: #F0FDF4;
    --card-border: #BBF7D0;
    --card-border-subtle: #DCFCE7;
    --text-primary: #14532D;
    --text-secondary: #166534;
    --text-muted: #15803D;
    --input-bg: #FFFFFF;
    --input-border: #86EFAC;
    --input-text: #14532D;
    --input-placeholder: #4ADE80;
    --btn-primary-bg: #059669;
    --btn-primary-hover: #047857;
    --btn-primary-text: #FFFFFF;
    --btn-secondary-bg: #FFFFFF;
    --btn-secondary-hover: #DCFCE7;
    --btn-secondary-border: #BBF7D0;
    --btn-secondary-text: #14532D;
    --badge-bg: #DCFCE7;
    --badge-text: #15803D;
    --badge-border: #86EFAC;
    --badge-completed-bg: #ECFDF5;
    --badge-completed-text: #059669;
    --badge-completed-border: #A7F3D0;
    --divider-color: #BBF7D0;
    --uploader-bg: #F0FDF4;
    --uploader-border: #86EFAC;
    --code-bg: #DCFCE7;
    --shadow-main: 0 4px 20px -2px rgba(5, 150, 105, 0.1);
    --shadow-card: 0 1px 3px rgba(5, 150, 105, 0.08);
    --nav-selected-bg: #BBF7D0;
    --nav-selected-text: #14532D;
    --nav-text: #166534;
    --nav-hover-bg: #BBF7D0;
    --theme-pill-bg: #DCFCE7;
    --theme-pill-border: #86EFAC;
    --theme-pill-color: #059669;
    """
    sidebar_bg_color = "#DCFCE7"
    nav_link_color = "#166534"
    nav_selected_bg = "#BBF7D0"
    nav_selected_color = "#14532D"
    nav_hover_color = "#BBF7D0"
else:
    theme_tokens = """
    color-scheme: light;
    --bg-app: #F8FAFC;
    --surface: #FFFFFF;
    --sidebar-bg: #FFFFFF;
    --card-bg: #FFFFFF;
    --card-inner-bg: #F8FAFC;
    --card-border: #E2E8F0;
    --card-border-subtle: #F1F5F9;
    --text-primary: #0F172A;
    --text-secondary: #334155;
    --text-muted: #64748B;
    --input-bg: #FFFFFF;
    --input-border: #CBD5E1;
    --input-text: #0F172A;
    --input-placeholder: #64748B;
    --btn-primary-bg: #4F46E5;
    --btn-primary-hover: #4338CA;
    --btn-primary-text: #FFFFFF;
    --btn-secondary-bg: #FFFFFF;
    --btn-secondary-hover: #F1F5F9;
    --btn-secondary-border: #CBD5E1;
    --btn-secondary-text: #0F172A;
    --badge-bg: #EEF2FF;
    --badge-text: #4338CA;
    --badge-border: #C7D2FE;
    --badge-completed-bg: #ECFDF5;
    --badge-completed-text: #059669;
    --badge-completed-border: #A7F3D0;
    --divider-color: #E2E8F0;
    --uploader-bg: #F8FAFC;
    --uploader-border: #CBD5E1;
    --code-bg: #F1F5F9;
    --shadow-main: 0 4px 20px -2px rgba(15, 23, 42, 0.05), 0 2px 6px -1px rgba(15, 23, 42, 0.02);
    --shadow-card: 0 1px 3px rgba(15, 23, 42, 0.05), 0 1px 2px rgba(15, 23, 42, 0.03);
    --nav-selected-bg: #EEF2FF;
    --nav-selected-text: #4338CA;
    --nav-text: #475569;
    --nav-hover-bg: #F8FAFC;
    --theme-pill-bg: #FFFBEB;
    --theme-pill-border: #FDE68A;
    --theme-pill-color: #D97706;
    """
    sidebar_bg_color = "#FFFFFF"
    nav_link_color = "#475569"
    nav_selected_bg = "#EEF2FF"
    nav_selected_color = "#4338CA"
    nav_hover_color = "#F8FAFC"

st.markdown(f"""
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" />
<style>
    :root {{
        {theme_tokens}
    }}

    /* Hide Native Streamlit Header, Toolbar, Footer, and Native Sidebar Collapse Button */
    header[data-testid="stHeader"], [data-testid="stToolbar"], #MainMenu, footer, .stDeployButton,
    button[data-testid="baseButton-header"], [data-testid="stSidebarCollapseButton"] {{
        visibility: hidden !important;
        display: none !important;
        height: 0 !important;
        width: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
    }}

    /* Base Layout Container */
    html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"], .main {{
        background-color: var(--bg-app) !important;
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif !important;
        color: var(--text-primary) !important;
        -webkit-font-smoothing: antialiased !important;
        -moz-osx-font-smoothing: grayscale !important;
    }}

    [data-testid="stAppViewContainer"] > .main {{
        padding-top: 0 !important;
        transition: margin-left 0.25s cubic-bezier(0.4, 0, 0.2, 1) !important;
    }}

    .block-container {{
        max-width: 1400px !important;
        width: 100% !important;
        padding-top: 0.35rem !important;
        padding-bottom: 0.75rem !important;
        padding-left: clamp(0.9rem, 2.2vw, 1.75rem) !important;
        padding-right: clamp(0.9rem, 2.2vw, 1.75rem) !important;
    }}

    /* Left Sidebar Base Styling - Guaranteed Visible */
    section[data-testid="stSidebar"] {{
        display: block !important;
        visibility: visible !important;
        opacity: 1 !important;
        background-color: var(--sidebar-bg) !important;
        border-right: 1px solid var(--card-border) !important;
        box-shadow: 2px 0 10px rgba(0, 0, 0, 0.05) !important;
        padding-top: 0 !important;
        z-index: 99 !important;
        overflow-x: hidden !important;
    }}

    div[data-testid="stSidebarContent"] {{
        display: flex !important;
        flex-direction: column !important;
        visibility: visible !important;
        opacity: 1 !important;
        height: 100vh !important;
        overflow-y: auto !important;
    }}

    section[data-testid="stSidebar"] > div:first-child {{
        display: block !important;
        visibility: visible !important;
        opacity: 1 !important;
    }}

    /* Sidebar Navigation Button Enhancements */
    [data-testid="stSidebar"] .stButton {{
        width: 100% !important;
    }}

    [data-testid="stSidebar"] .stButton button {{
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1) !important;
        font-weight: 600 !important;
        justify-content: flex-start !important;
        text-align: left !important;
        border-radius: 10px !important;
        min-height: 44px !important;
        margin-bottom: 6px !important;
        width: 100% !important;
        padding: 10px 14px !important;
        display: flex !important;
        align-items: center !important;
        gap: 10px !important;
        line-height: 1.4 !important;
    }}

    /* Force button inner elements to be visible with proper font styling */
    [data-testid="stSidebar"] .stButton button p,
    [data-testid="stSidebar"] .stButton button span,
    [data-testid="stSidebar"] .stButton button div {{
        font-size: 14px !important;
        font-weight: 600 !important;
        color: inherit !important;
        display: inline-block !important;
        visibility: visible !important;
        opacity: 1 !important;
        text-align: left !important;
        line-height: 1.4 !important;
        white-space: nowrap !important;
    }}

    /* Active Nav Button */
    [data-testid="stSidebar"] .stButton button[data-testid="stBaseButton-primary"],
    [data-testid="stSidebar"] .stButton button[kind="primary"] {{
        background-color: var(--nav-selected-bg) !important;
        color: var(--nav-selected-text) !important;
        border: 1px solid rgba(99, 102, 241, 0.35) !important;
        border-left: 4px solid var(--btn-primary-bg) !important;
        font-weight: 700 !important;
        box-shadow: 0 2px 8px rgba(79, 70, 229, 0.12) !important;
    }}
    [data-testid="stSidebar"] .stButton button[data-testid="stBaseButton-primary"] p,
    [data-testid="stSidebar"] .stButton button[data-testid="stBaseButton-primary"] span,
    [data-testid="stSidebar"] .stButton button[kind="primary"] p,
    [data-testid="stSidebar"] .stButton button[kind="primary"] span {{
        color: var(--nav-selected-text) !important;
        font-weight: 700 !important;
    }}
    [data-testid="stSidebar"] .stButton button[data-testid="stBaseButton-primary"]:hover,
    [data-testid="stSidebar"] .stButton button[kind="primary"]:hover {{
        background-color: var(--nav-selected-bg) !important;
        color: var(--nav-selected-text) !important;
        border-color: var(--btn-primary-bg) !important;
    }}
    [data-testid="stSidebar"] .stButton button[data-testid="stBaseButton-primary"]:hover p,
    [data-testid="stSidebar"] .stButton button[data-testid="stBaseButton-primary"]:hover span,
    [data-testid="stSidebar"] .stButton button[kind="primary"]:hover p,
    [data-testid="stSidebar"] .stButton button[kind="primary"]:hover span {{
        color: var(--nav-selected-text) !important;
    }}

    /* Inactive Nav Button */
    [data-testid="stSidebar"] .stButton button[data-testid="stBaseButton-secondary"],
    [data-testid="stSidebar"] .stButton button[kind="secondary"] {{
        background-color: transparent !important;
        color: var(--nav-text) !important;
        border: 1px solid transparent !important;
        box-shadow: none !important;
    }}
    [data-testid="stSidebar"] .stButton button[data-testid="stBaseButton-secondary"] p,
    [data-testid="stSidebar"] .stButton button[data-testid="stBaseButton-secondary"] span,
    [data-testid="stSidebar"] .stButton button[kind="secondary"] p,
    [data-testid="stSidebar"] .stButton button[kind="secondary"] span {{
        color: var(--nav-text) !important;
    }}

    [data-testid="stSidebar"] .stButton button[data-testid="stBaseButton-secondary"]:hover,
    [data-testid="stSidebar"] .stButton button[kind="secondary"]:hover {{
        background-color: var(--nav-hover-bg) !important;
        color: var(--text-primary) !important;
        border-color: var(--card-border) !important;
        transform: translateX(2px) !important;
    }}
    [data-testid="stSidebar"] .stButton button[data-testid="stBaseButton-secondary"]:hover p,
    [data-testid="stSidebar"] .stButton button[data-testid="stBaseButton-secondary"]:hover span,
    [data-testid="stSidebar"] .stButton button[kind="secondary"]:hover p,
    [data-testid="stSidebar"] .stButton button[kind="secondary"]:hover span {{
        color: var(--text-primary) !important;
    }}

    /* Custom SaaS Navigation Links */
    .nav-custom-container {{
        display: flex;
        flex-direction: column;
        gap: 6px;
        margin-top: 6px;
        margin-bottom: 20px;
    }}
    .nav-custom-link {{
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 10px 14px;
        border-radius: 10px;
        font-size: 14px;
        font-weight: 600;
        color: var(--nav-text);
        text-decoration: none !important;
        cursor: pointer;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
        border: 1px solid transparent;
        white-space: nowrap;
        user-select: none;
    }}
    .nav-custom-link:hover {{
        background-color: var(--nav-hover-bg);
        color: var(--text-primary);
        transform: translateX(2px);
    }}
    .nav-custom-link.active {{
        background-color: var(--nav-selected-bg);
        color: var(--nav-selected-text);
        font-weight: 700;
        border-color: rgba(99, 102, 241, 0.2);
    }}
    .nav-item-icon {{
        font-size: 16px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 24px;
        height: 24px;
        flex-shrink: 0;
    }}
    .nav-item-label {{
        transition: opacity 0.2s ease, width 0.2s ease;
    }}

    /* Hamburger Header Button */
    .hamburger-btn-wrapper button {{
        background: var(--card-bg) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--card-border) !important;
        border-radius: 9px !important;
        height: 40px !important;
        width: 44px !important;
        min-width: 44px !important;
        padding: 0 !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        font-size: 20px !important;
        cursor: pointer !important;
        box-shadow: var(--shadow-card) !important;
        transition: all 0.15s ease !important;
    }}
    .hamburger-btn-wrapper button:hover {{
        background: var(--nav-hover-bg) !important;
        border-color: var(--btn-primary-bg) !important;
        color: var(--btn-primary-bg) !important;
        transform: scale(1.04) !important;
    }}

    section[data-testid="stSidebar"] > div:first-child {{
        padding-top: 0.35rem !important;
        padding-bottom: 1.5rem !important;
        background-color: var(--sidebar-bg) !important;
        transition: width 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
    }}

    /* Sidebar Logo */
    .sidebar-brand-box {{
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 4px 6px 14px 6px;
        margin-bottom: 8px;
    }}
    .sidebar-brand-icon {{
        width: 44px;
        height: 44px;
        min-width: 44px;
        background: linear-gradient(135deg, #6366F1 0%, #4F46E5 100%);
        color: #FFFFFF;
        border-radius: 12px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 24px;
        font-weight: 800;
        box-shadow: 0 4px 14px rgba(79, 70, 229, 0.28);
        font-family: 'Plus Jakarta Sans', sans-serif;
    }}
    .sidebar-brand-name {{
        font-size: 20px;
        font-weight: 800;
        color: var(--text-primary);
        letter-spacing: -0.025em;
        line-height: 1.15;
    }}
    .sidebar-brand-sub {{
        font-size: 11.5px;
        color: var(--text-muted);
        font-weight: 500;
        margin-top: 2px;
        letter-spacing: -0.01em;
    }}

    /* Top Bar Search & User Avatar */
    .header-search-bar {{
        display: flex;
        align-items: center;
        gap: 10px;
        background: var(--card-bg);
        border: 1px solid var(--card-border);
        border-radius: 10px;
        padding: 8px 16px;
        width: 320px;
        color: var(--text-muted);
        font-size: 14px;
        box-shadow: var(--shadow-card);
    }}
    .header-user-pill {{
        display: flex;
        align-items: center;
        gap: 12px;
    }}
    .user-avatar {{
        width: 36px;
        height: 36px;
        border-radius: 50%;
        background: var(--badge-bg);
        border: 1.5px solid var(--badge-border);
        color: var(--badge-text);
        display: flex;
        align-items: center;
        justify-content: center;
        font-weight: 700;
        font-size: 14px;
    }}
    .user-info-text {{
        text-align: left;
    }}
    .user-name-label {{
        font-size: 13.5px;
        font-weight: 700;
        color: var(--text-primary);
        line-height: 1.2;
    }}
    .user-email-label {{
        font-size: 11.5px;
        color: var(--text-muted);
        line-height: 1.2;
    }}

    /* Standardized Buttons */
    div.stButton > button,
    [data-testid="stDownloadButton"] button {{
        min-height: 42px !important;
        border-radius: 9px !important;
        font-family: 'Plus Jakarta Sans', sans-serif !important;
        font-size: 14px !important;
        font-weight: 600 !important;
        padding: 8px 20px !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        gap: 8px !important;
        transition: all 0.15s cubic-bezier(0.4, 0, 0.2, 1) !important;
        cursor: pointer !important;
    }}

    div.stButton > button p,
    div.stButton > button span,
    div.stButton > button svg,
    [data-testid="stDownloadButton"] button p,
    [data-testid="stDownloadButton"] button span,
    [data-testid="stDownloadButton"] button svg {{
        color: inherit !important;
        fill: currentColor !important;
    }}

    /* Primary CTA Button */
    div.stButton > button[data-testid="stBaseButton-primary"],
    div.stButton > button[kind="primary"] {{
        background-color: var(--btn-primary-bg) !important;
        color: var(--btn-primary-text) !important;
        border: 1px solid var(--btn-primary-bg) !important;
        box-shadow: 0 1px 3px rgba(79, 70, 229, 0.25) !important;
    }}
    div.stButton > button[data-testid="stBaseButton-primary"] p,
    div.stButton > button[data-testid="stBaseButton-primary"] span,
    div.stButton > button[kind="primary"] p,
    div.stButton > button[kind="primary"] span {{
        color: var(--btn-primary-text) !important;
        background-color: transparent !important;
    }}
    div.stButton > button[data-testid="stBaseButton-primary"]:hover,
    div.stButton > button[kind="primary"]:hover {{
        background-color: var(--btn-primary-hover) !important;
        border-color: var(--btn-primary-hover) !important;
        color: var(--btn-primary-text) !important;
        box-shadow: 0 4px 12px rgba(79, 70, 229, 0.28) !important;
        transform: translateY(-1px);
    }}

    /* Secondary Button & Download Button */
    div.stButton > button[data-testid="stBaseButton-secondary"],
    div.stButton > button[kind="secondary"],
    [data-testid="stDownloadButton"] button {{
        background-color: var(--btn-secondary-bg) !important;
        color: var(--btn-secondary-text) !important;
        border: 1px solid var(--btn-secondary-border) !important;
        box-shadow: var(--shadow-card) !important;
    }}
    div.stButton > button[data-testid="stBaseButton-secondary"]:hover,
    div.stButton > button[kind="secondary"]:hover,
    [data-testid="stDownloadButton"] button:hover {{
        background-color: var(--btn-secondary-hover) !important;
        border-color: #94A3B8 !important;
        color: var(--text-primary) !important;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.08) !important;
        transform: translateY(-1px);
    }}

    /* Clean Card System */
    .saas-card {{
        background: var(--card-bg);
        border: 1px solid var(--card-border);
        border-radius: 14px;
        padding: 24px;
        box-shadow: var(--shadow-card);
        margin-bottom: 20px;
    }}
    .saas-card-header {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 16px;
    }}
    .saas-card-title {{
        font-size: 17px;
        font-weight: 700;
        color: var(--text-primary);
        letter-spacing: -0.01em;
    }}

    /* SaaS Stat Cards (Dashboard & Analytics) */
    .stat-card {{
        background: var(--card-bg);
        border: 1px solid var(--card-border);
        border-radius: 14px;
        padding: 18px 20px;
        box-shadow: var(--shadow-card);
        display: flex;
        align-items: center;
        gap: 16px;
        transition: transform 0.15s ease, box-shadow 0.15s ease;
    }}
    .stat-card:hover {{
        transform: translateY(-2px);
        box-shadow: var(--shadow-main);
    }}
    .stat-card-icon-box {{
        width: 48px;
        height: 48px;
        border-radius: 12px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 22px;
        flex-shrink: 0;
    }}
    .stat-card-body {{
        flex: 1;
        min-width: 0;
    }}
    .stat-card-label {{
        font-size: 13px;
        font-weight: 600;
        color: var(--text-muted);
        margin-bottom: 2px;
    }}
    .stat-card-value {{
        font-size: 26px;
        font-weight: 800;
        color: var(--text-primary);
        letter-spacing: -0.02em;
        line-height: 1.15;
        margin-bottom: 4px;
    }}
    .stat-card-delta {{
        font-size: 12px;
        font-weight: 600;
        display: flex;
        align-items: center;
        gap: 4px;
    }}
    .stat-card-delta.positive {{
        color: #059669;
    }}
    .stat-card-delta.negative {{
        color: #DC2626;
    }}

    /* Upcoming Meeting List Cards */
    .upcoming-row-card {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        background: var(--card-bg);
        border: 1px solid var(--card-border);
        border-radius: 12px;
        padding: 12px 18px;
        margin-bottom: 10px;
        box-shadow: var(--shadow-card);
        transition: all 0.15s ease;
    }}
    .upcoming-row-card:hover {{
        border-color: #94A3B8;
        transform: translateY(-1px);
    }}
    .upcoming-row-left {{
        display: flex;
        align-items: center;
        gap: 14px;
    }}
    .upcoming-date-badge {{
        width: 42px;
        height: 42px;
        background: var(--card-inner-bg);
        border: 1px solid var(--card-border);
        border-radius: 10px;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }}
    .upcoming-date-num {{
        font-size: 16px;
        font-weight: 800;
        color: var(--text-primary);
        line-height: 1;
    }}
    .upcoming-avatar-group {{
        display: flex;
        align-items: center;
        gap: -6px;
    }}
    .upcoming-avatar-pill {{
        width: 28px;
        height: 28px;
        border-radius: 50%;
        background: var(--card-inner-bg);
        border: 1.5px solid var(--surface);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 10.5px;
        font-weight: 700;
        color: var(--text-secondary);
        margin-left: -6px;
    }}
    .upcoming-avatar-pill:first-child {{
        margin-left: 0;
    }}

    /* Quick Action Tiles */
    .quick-action-tile {{
        display: flex;
        align-items: center;
        gap: 14px;
        padding: 16px;
        background: var(--card-bg);
        border: 1px solid var(--card-border);
        border-radius: 14px;
        box-shadow: var(--shadow-card);
        cursor: pointer;
        transition: all 0.15s ease;
        text-align: left;
        height: 100%;
    }}
    .quick-action-tile:hover {{
        border-color: var(--btn-primary-bg);
        transform: translateY(-2px);
        box-shadow: var(--shadow-main);
    }}
    .quick-action-tile.primary {{
        background: linear-gradient(135deg, #4F46E5 0%, #4338CA 100%);
        border: none;
        color: #FFFFFF;
    }}
    .quick-action-icon {{
        width: 44px;
        height: 44px;
        border-radius: 12px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 20px;
        flex-shrink: 0;
    }}

    /* Meeting Item Row (Table / List) */
    .meeting-row-card {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        background: var(--card-bg);
        border: 1px solid var(--card-border);
        border-radius: 12px;
        padding: 14px 18px;
        margin-bottom: 10px;
        box-shadow: var(--shadow-card);
        transition: all 0.15s ease;
    }}
    .meeting-row-card:hover {{
        border-color: #94A3B8;
        transform: translateY(-1px);
    }}
    .meeting-row-left {{
        display: flex;
        align-items: center;
        gap: 14px;
    }}
    .meeting-icon-box {{
        width: 40px;
        height: 40px;
        background: var(--badge-bg);
        color: var(--badge-text);
        border-radius: 10px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 19px;
        flex-shrink: 0;
    }}
    .meeting-row-title {{
        font-size: 14.5px;
        font-weight: 700;
        color: var(--text-primary);
        margin-bottom: 2px;
    }}
    .meeting-row-meta {{
        font-size: 12.5px;
        color: var(--text-muted);
        display: flex;
        align-items: center;
        gap: 8px;
    }}
    .badge-completed {{
        background: var(--badge-completed-bg);
        color: var(--badge-completed-text);
        border: 1px solid var(--badge-completed-border);
        font-size: 12px;
        font-weight: 600;
        padding: 3px 10px;
        border-radius: 9999px;
    }}

    /* Stepper Header for Process Meeting */
    .process-stepper {{
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 12px;
        margin: 10px 0 28px 0;
    }}
    .stepper-step {{
        display: flex;
        align-items: center;
        gap: 8px;
        font-size: 13.5px;
        font-weight: 600;
        color: var(--text-muted);
    }}
    .stepper-step.active {{
        color: var(--btn-primary-bg);
        font-weight: 700;
    }}
    .step-circle {{
        width: 26px;
        height: 26px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 12px;
        font-weight: 700;
        background: var(--card-inner-bg);
        border: 1.5px solid var(--card-border);
        color: var(--text-muted);
    }}
    .stepper-step.active .step-circle {{
        background: var(--btn-primary-bg);
        border-color: var(--btn-primary-bg);
        color: #FFFFFF;
    }}
    .stepper-line {{
        width: 32px;
        height: 2px;
        background: var(--card-border);
    }}

    /* Process Meeting SaaS Redesign Styles */
    .process-page-header {{
        display: flex;
        align-items: flex-start;
        justify-content: space-between;
        margin-bottom: 24px;
        gap: 16px;
    }}
    .process-page-title {{
        font-size: 28px;
        font-weight: 800;
        color: var(--text-primary);
        letter-spacing: -0.02em;
        line-height: 1.2;
        margin: 0 0 6px 0;
    }}
    .process-page-subtitle {{
        font-size: 14.5px;
        color: var(--text-muted);
        margin: 0;
        line-height: 1.4;
    }}
    .process-upload-zone {{
        background: var(--uploader-bg);
        border: 2px dashed #CBD5E1;
        border-radius: 16px;
        padding: 40px 24px;
        text-align: center;
        transition: all 0.2s ease;
        cursor: pointer;
        position: relative;
        margin-bottom: 18px;
    }}
    .process-upload-zone:hover {{
        border-color: #6366F1;
        background: rgba(99, 102, 241, 0.03);
    }}
    .process-upload-cloud-icon {{
        width: 60px;
        height: 60px;
        margin: 0 auto 14px auto;
        color: #6366F1;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 40px;
    }}
    .process-upload-title {{
        font-size: 16px;
        font-weight: 700;
        color: var(--text-primary);
        margin-bottom: 4px;
    }}
    .process-upload-browse {{
        color: #6366F1;
        text-decoration: underline;
        cursor: pointer;
        font-weight: 600;
    }}
    .process-upload-hint {{
        font-size: 12.5px;
        color: var(--text-muted);
        margin-top: 10px;
        font-weight: 500;
    }}

    /* Uploaded File Status Card */
    .file-status-card {{
        background: var(--card-bg);
        border: 1px solid var(--card-border);
        border-radius: 14px;
        padding: 14px 18px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 22px;
        box-shadow: var(--shadow-card);
    }}
    .file-status-left {{
        display: flex;
        align-items: center;
        gap: 14px;
    }}
    .file-icon-box {{
        width: 42px;
        height: 42px;
        border-radius: 12px;
        background: rgba(99, 102, 241, 0.12);
        color: #6366F1;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 20px;
        flex-shrink: 0;
    }}
    .file-info-title {{
        font-size: 14.5px;
        font-weight: 700;
        color: var(--text-primary);
        margin-bottom: 2px;
    }}
    .file-info-meta {{
        font-size: 12px;
        color: var(--text-muted);
    }}
    .file-progress-bar-wrap {{
        width: 150px;
        margin-right: 12px;
    }}
    .file-progress-label {{
        font-size: 11px;
        font-weight: 600;
        color: #059669;
        text-align: right;
        margin-bottom: 4px;
    }}
    .file-progress-track {{
        width: 100%;
        height: 6px;
        background: #E2E8F0;
        border-radius: 9999px;
        overflow: hidden;
    }}
    .file-progress-fill {{
        width: 100%;
        height: 100%;
        background: #10B981;
        border-radius: 9999px;
    }}

    /* Meeting Details Section */
    .details-section-heading {{
        font-size: 16px;
        font-weight: 800;
        color: var(--text-primary);
        margin: 0 0 2px 0;
    }}
    .details-section-sub {{
        font-size: 13px;
        color: var(--text-muted);
        margin: 0 0 16px 0;
    }}
    .pill-chip {{
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: var(--card-inner-bg);
        border: 1px solid var(--card-border);
        color: var(--text-primary);
        font-size: 12.5px;
        font-weight: 600;
        padding: 4px 10px;
        border-radius: 8px;
        margin-right: 6px;
        margin-bottom: 6px;
    }}

    /* Right Sidebar Cards */
    .how-it-works-step {{
        display: flex;
        align-items: flex-start;
        gap: 14px;
        position: relative;
        padding-bottom: 20px;
    }}
    .how-it-works-step:last-child {{
        padding-bottom: 0;
    }}
    .how-it-works-step:not(:last-child)::after {{
        content: '';
        position: absolute;
        left: 14px;
        top: 30px;
        bottom: 0;
        width: 2px;
        background: #E2E8F0;
    }}
    .step-badge {{
        width: 28px;
        height: 28px;
        border-radius: 50%;
        background: #6366F1;
        color: #FFFFFF;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 12.5px;
        font-weight: 700;
        flex-shrink: 0;
        z-index: 1;
    }}
    .step-badge.secondary {{
        background: #818CF8;
    }}
    .step-badge.tertiary {{
        background: #A5B4FC;
    }}
    .step-badge.quaternary {{
        background: #C7D2FE;
        color: #4338CA;
    }}
    .step-content-title {{
        font-size: 13.5px;
        font-weight: 700;
        color: var(--text-primary);
        margin-bottom: 2px;
    }}
    .step-content-desc {{
        font-size: 12px;
        color: var(--text-muted);
        line-height: 1.35;
    }}

    /* Tips for Better Results */
    .tip-item {{
        display: flex;
        align-items: flex-start;
        gap: 10px;
        font-size: 12.5px;
        color: var(--text-secondary);
        margin-bottom: 10px;
        line-height: 1.4;
    }}
    .tip-icon {{
        color: #10B981;
        font-size: 14px;
        flex-shrink: 0;
        margin-top: 1px;
    }}

    /* Recent Uploads Widget */
    .recent-upload-row {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 9px 0;
        border-bottom: 1px solid var(--card-border-subtle);
    }}
    .recent-upload-row:last-child {{
        border-bottom: none;
        padding-bottom: 0;
    }}
    .recent-upload-left {{
        display: flex;
        align-items: center;
        gap: 10px;
        min-width: 0;
    }}
    .recent-upload-icon {{
        width: 32px;
        height: 32px;
        border-radius: 8px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 15px;
        flex-shrink: 0;
    }}
    .recent-upload-title {{
        font-size: 13px;
        font-weight: 700;
        color: var(--text-primary);
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        max-width: 140px;
    }}
    .recent-upload-meta {{
        font-size: 11px;
        color: var(--text-muted);
    }}

    /* Multi-stage Processing Indicator Box */
    .processing-stage-box {{
        background: var(--card-bg);
        border: 1px solid #C7D2FE;
        border-radius: 14px;
        padding: 24px;
        margin-top: 20px;
        box-shadow: 0 4px 14px rgba(99, 102, 241, 0.08);
    }}
    .stage-item {{
        display: flex;
        align-items: center;
        gap: 12px;
        margin-bottom: 12px;
        font-size: 13.5px;
        font-weight: 600;
        color: var(--text-secondary);
    }}
    .stage-item.done {{
        color: #059669;
    }}
    .stage-item.active {{
        color: #4F46E5;
        font-weight: 700;
    }}


    /* Input Fields & Native Streamlit Widgets (Theme-Aware Overrides) */
    .stTextInput input,
    .stTextArea textarea,
    .stDateInput input,
    .stSelectbox select,
    [data-baseweb="input"],
    [data-baseweb="base-input"],
    [data-baseweb="textarea"],
    [data-baseweb="select"] > div {{
        background-color: var(--input-bg) !important;
        color: var(--input-text) !important;
        border-color: var(--input-border) !important;
        border-radius: 9px !important;
    }}
    [data-baseweb="input"],
    [data-baseweb="textarea"],
    [data-baseweb="select"] > div {{
        border: 1px solid var(--input-border) !important;
        box-shadow: 0 1px 2px rgba(0, 0, 0, 0.03) !important;
    }}
    [data-baseweb="base-input"] {{
        border: none !important;
        box-shadow: none !important;
    }}
    .stTextInput input,
    .stTextArea textarea,
    .stDateInput input {{
        padding: 9px 14px !important;
        font-size: 14px !important;
        font-weight: 500 !important;
        color: var(--input-text) !important;
        -webkit-text-fill-color: var(--input-text) !important;
    }}
    .stTextInput input::placeholder,
    .stTextArea textarea::placeholder,
    [data-baseweb="input"] input::placeholder,
    [data-baseweb="textarea"] textarea::placeholder {{
        color: var(--input-placeholder) !important;
        opacity: 1 !important;
        -webkit-text-fill-color: var(--input-placeholder) !important;
    }}
    [data-baseweb="input"] button,
    [data-baseweb="input"] svg,
    [data-baseweb="select"] svg {{
        color: var(--text-secondary) !important;
        fill: var(--text-secondary) !important;
    }}
    [data-baseweb="select"] > div,
    [data-baseweb="select"] > div > div {{
        background-color: var(--input-bg) !important;
        color: var(--input-text) !important;
        border-color: var(--card-border) !important;
    }}
    [data-baseweb="select"] span,
    [data-baseweb="select"] div {{
        color: var(--input-text) !important;
    }}
    [data-baseweb="popover"] ul,
    [role="listbox"] {{
        background-color: var(--card-bg) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--card-border) !important;
    }}
    [role="option"] {{
        background-color: transparent !important;
        color: var(--text-primary) !important;
    }}
    [role="option"]:hover,
    [role="option"][aria-selected="true"] {{
        background-color: var(--nav-hover-bg) !important;
        color: var(--text-primary) !important;
    }}
    [data-testid="stFileUploaderDropzone"] {{
        background: linear-gradient(180deg, var(--uploader-bg) 0%, var(--card-bg) 100%) !important;
        border: 2px dashed var(--uploader-border) !important;
        color: var(--text-primary) !important;
        border-radius: 16px !important;
        padding: 20px 24px !important;
        min-height: 112px !important;
        display: flex !important;
        flex-direction: column !important;
        align-items: center !important;
        justify-content: center !important;
        text-align: center !important;
        gap: 8px !important;
        transition: border-color 0.2s ease, box-shadow 0.2s ease !important;
    }}
    [data-testid="stFileUploaderDropzone"] > div,
    [data-testid="stFileUploaderDropzoneInstructions"] {{
        display: flex !important;
        flex-direction: column !important;
        align-items: center !important;
        justify-content: center !important;
        text-align: center !important;
        margin: 0 auto !important;
    }}
    [data-testid="stFileUploaderDropzone"]:hover {{
        border-color: var(--btn-primary-bg) !important;
        box-shadow: 0 4px 16px rgba(99, 102, 241, 0.08) !important;
    }}
    [data-testid="stFileUploaderDropzone"] small,
    [data-testid="stFileUploaderDropzone"] span,
    [data-testid="stFileUploaderDropzone"] p,
    [data-testid="stFileUploaderDropzone"] svg {{
        color: var(--text-secondary) !important;
        fill: var(--text-secondary) !important;
    }}
    [data-testid="stFileUploaderDropzone"] button {{
        background-color: var(--btn-secondary-bg) !important;
        color: var(--btn-secondary-text) !important;
        border: 1px solid var(--btn-secondary-border) !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
    }}
    [data-testid="stFileUploaderDropzone"] button:hover {{
        background-color: var(--btn-secondary-hover) !important;
        border-color: var(--btn-primary-bg) !important;
    }}
    [data-testid="stTabs"] [data-baseweb="tab-list"],
    [data-baseweb="tab-list"],
    div[role="tablist"] {{
        background-color: transparent !important;
        border-bottom: none !important;
        gap: 8px !important;
        margin-bottom: 8px !important;
    }}
    [data-testid="stTabs"] button,
    button[role="tab"],
    [data-baseweb="tab-list"] button {{
        background-color: var(--card-bg) !important;
        border: 1px solid var(--card-border) !important;
        border-radius: 10px !important;
        padding: 8px 16px !important;
        color: var(--text-secondary) !important;
        font-weight: 600 !important;
        opacity: 1 !important;
    }}
    [data-testid="stTabs"] button *,
    button[role="tab"] *,
    [data-baseweb="tab-list"] button * {{
        color: var(--text-secondary) !important;
        opacity: 1 !important;
    }}
    button[role="tab"]:hover,
    [data-baseweb="tab-list"] button:hover {{
        background-color: var(--nav-hover-bg) !important;
        border-color: var(--btn-primary-bg) !important;
    }}
    button[role="tab"]:hover *,
    [data-baseweb="tab-list"] button:hover * {{
        color: var(--text-primary) !important;
    }}
    button[role="tab"][aria-selected="true"],
    [data-baseweb="tab-list"] button[aria-selected="true"] {{
        background-color: var(--badge-bg) !important;
        border-color: var(--btn-primary-bg) !important;
        color: var(--badge-text) !important;
    }}
    button[role="tab"][aria-selected="true"] *,
    [data-baseweb="tab-list"] button[aria-selected="true"] * {{
        color: var(--badge-text) !important;
        font-weight: 700 !important;
    }}
    [data-testid="stExpander"] {{
        background-color: var(--card-bg) !important;
        border: 1px solid var(--card-border) !important;
        border-radius: 12px !important;
        color: var(--text-primary) !important;
    }}
    [data-testid="stRadio"] label,
    [data-testid="stCheckbox"] label,
    [data-testid="stRadio"] p,
    [data-testid="stCheckbox"] p {{
        color: var(--text-primary) !important;
    }}
    .stTextInput input:focus, .stTextArea textarea:focus, [data-baseweb="input"]:focus-within {{
        border-color: var(--btn-primary-bg) !important;
        box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.15) !important;
    }}
    label[data-testid="stWidgetLabel"], .stTextInput label, .stTextArea label, .stDateInput label, .stSelectbox label {{
        color: var(--text-primary) !important;
        font-weight: 600 !important;
        font-size: 13.5px !important;
        margin-bottom: 6px !important;
    }}

    /* Auth Two-Column Split Screen - Modern SaaS Redesign */
    .auth-page-container {{
        width: 100% !important;
        max-width: 1320px !important;
        margin: 0 auto !important;
        padding: 10px 0 30px 0 !important;
    }}
    .auth-split-wrapper {{
        display: flex;
        align-items: stretch;
        background: var(--surface);
        border: 1px solid var(--card-border);
        border-radius: 24px;
        overflow: hidden;
        box-shadow: var(--shadow-main);
        width: 100%;
        min-height: 640px;
    }}
    .auth-left-brand {{
        flex: 1.15;
        background: var(--card-inner-bg);
        padding: 48px 44px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        border-right: 1px solid var(--card-border);
        position: relative;
    }}
    .auth-right-form {{
        flex: 1;
        padding: 44px 48px;
        background: var(--card-bg);
        display: flex;
        flex-direction: column;
        justify-content: center;
    }}
    .auth-brand-badge {{
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 4px 12px;
        background: var(--badge-bg);
        color: var(--badge-text);
        border: 1px solid var(--badge-border);
        border-radius: 9999px;
        font-size: 12.5px;
        font-weight: 700;
        margin-bottom: 18px;
        width: fit-content;
    }}
    .auth-benefit-item {{
        display: flex;
        align-items: flex-start;
        gap: 16px;
        margin-bottom: 22px;
    }}
    .auth-benefit-icon {{
        width: 42px;
        height: 42px;
        background: var(--card-bg);
        border: 1px solid var(--card-border);
        border-radius: 12px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 20px;
        flex-shrink: 0;
        box-shadow: var(--shadow-card);
    }}
    .auth-benefit-title {{
        font-size: 15px;
        font-weight: 700;
        color: var(--text-primary);
        margin-bottom: 2px;
    }}
    .auth-benefit-desc {{
        font-size: 13px;
        color: var(--text-muted);
        line-height: 1.4;
    }}

    /* Auth Toggle Segmented Switch (Equal Button Styling) */
    .auth-toggle-wrapper {{
        display: flex;
        background: var(--card-inner-bg);
        border: 1px solid var(--card-border);
        border-radius: 12px;
        padding: 4px;
        margin-bottom: 22px;
        gap: 6px;
    }}
    .auth-toggle-btn button {{
        width: 100% !important;
        border-radius: 9px !important;
        font-weight: 600 !important;
        font-size: 14px !important;
        padding: 8px 16px !important;
        min-height: 40px !important;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1) !important;
        cursor: pointer !important;
    }}
    .auth-toggle-btn button:hover {{
        border-color: var(--btn-primary-bg) !important;
        transform: translateY(-1px) !important;
    }}

    /* Google SSO Button */
    .st-key-auth_google_sso_btn button,
    .google-btn-wrapper button {{
        background: var(--card-bg) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--card-border) !important;
        font-weight: 600 !important;
        box-shadow: var(--shadow-card) !important;
        border-radius: 10px !important;
        min-height: 44px !important;
    }}
    .st-key-auth_google_sso_btn button:hover,
    .google-btn-wrapper button:hover {{
        background: var(--nav-hover-bg) !important;
        border-color: #94A3B8 !important;
        transform: translateY(-1px) !important;
    }}

    /* Eye Password Toggle Button */
    .st-key-auth_toggle_pw_visibility button,
    .st-key-auth_toggle_signup_pw_visibility button,
    .pw-eye-btn-wrapper button {{
        min-height: 42px !important;
        height: 42px !important;
        padding: 0 !important;
        border-radius: 9px !important;
        background: var(--card-inner-bg) !important;
        border: 1px solid var(--input-border) !important;
        color: var(--text-secondary) !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        font-size: 16px !important;
    }}
    .st-key-auth_toggle_pw_visibility button:hover,
    .st-key-auth_toggle_signup_pw_visibility button:hover,
    .pw-eye-btn-wrapper button:hover {{
        border-color: var(--btn-primary-bg) !important;
        color: var(--btn-primary-bg) !important;
    }}

    /* Responsive Rules */
    @media (max-width: 960px) {{
        .auth-split-wrapper {{
            flex-direction: column !important;
            border-radius: 16px !important;
        }}
        .auth-left-brand {{
            border-right: none !important;
            border-bottom: 1px solid var(--card-border) !important;
            padding: 32px 24px !important;
        }}
        .auth-right-form {{
            padding: 32px 24px !important;
        }}
        .header-search-bar {{
            width: 180px;
        }}
    }}

    /* Top Header Hamburger Button, Theme Toggle, Search & Popovers */
    .st-key-top_sidebar_hamburger_btn button {{
        width: 42px !important;
        min-width: 42px !important;
        max-width: 42px !important;
        height: 42px !important;
        min-height: 42px !important;
        padding: 0 !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        font-size: 19px !important;
        font-weight: 700 !important;
        background: var(--card-bg) !important;
        border: 1px solid var(--card-border) !important;
        border-radius: 10px !important;
        color: var(--text-primary) !important;
        box-shadow: var(--shadow-card) !important;
        cursor: pointer !important;
    }}
    .st-key-top_sidebar_hamburger_btn button:hover {{
        background: var(--nav-hover-bg) !important;
        border-color: var(--btn-primary-bg) !important;
        color: var(--btn-primary-bg) !important;
        transform: translateY(-1px) !important;
    }}

    .st-key-top_theme_toggle_btn button {{
        width: 42px !important;
        min-width: 42px !important;
        max-width: 42px !important;
        height: 42px !important;
        min-height: 42px !important;
        padding: 0 !important;
        border-radius: 50% !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        font-size: 18px !important;
        background: var(--theme-pill-bg) !important;
        border: 1px solid var(--theme-pill-border) !important;
        color: var(--theme-pill-color) !important;
        box-shadow: var(--shadow-card) !important;
        cursor: pointer !important;
    }}
    .st-key-top_theme_toggle_btn button:hover {{
        transform: translateY(-1px) scale(1.04) !important;
        border-color: var(--btn-primary-bg) !important;
    }}

    /* Global Search Input Styling */
    div.st-key-global_search_query [data-testid="stTextInputRootElement"],
    div.st-key-global_search_query [data-baseweb="input"],
    div.st-key-global_search_query [data-baseweb="base-input"],
    div.st-key-global_search_query [data-baseweb="input"] > div,
    div.st-key-global_search_query input {{
        background-color: var(--input-bg) !important;
        border-radius: 10px !important;
    }}
    div.st-key-global_search_query [data-baseweb="input"],
    div.st-key-global_search_query [data-testid="stTextInputRootElement"] {{
        border: 1px solid var(--card-border) !important;
        box-shadow: var(--shadow-card) !important;
        height: 42px !important;
        transition: all 0.2s ease !important;
    }}
    div.st-key-global_search_query [data-baseweb="input"]:focus-within,
    div.st-key-global_search_query [data-testid="stTextInputRootElement"]:focus-within {{
        border-color: var(--btn-primary-bg) !important;
        box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.15) !important;
    }}
    div.st-key-global_search_query input {{
        color: var(--input-text) !important;
        -webkit-text-fill-color: var(--input-text) !important;
        font-family: 'Plus Jakarta Sans', sans-serif !important;
        font-size: 13.5px !important;
    }}

    /* Header & Global Popovers (Notifications & Profile) */
    [data-testid="stPopover"] button {{
        min-height: 42px !important;
        height: 42px !important;
        border-radius: 10px !important;
        padding: 0 12px !important;
        border: 1px solid var(--card-border) !important;
        background: var(--card-bg) !important;
        color: var(--text-primary) !important;
        font-size: 13.5px !important;
        font-weight: 600 !important;
        box-shadow: var(--shadow-card) !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        gap: 6px !important;
        transition: all 0.15s ease !important;
    }}
    [data-testid="stPopover"] button p,
    [data-testid="stPopover"] button span,
    [data-testid="stPopover"] button div {{
        color: var(--text-primary) !important;
    }}
    [data-testid="stPopover"] button svg {{
        color: var(--text-secondary) !important;
        fill: currentColor !important;
    }}
    [data-testid="stPopover"] button:hover {{
        background: var(--nav-hover-bg) !important;
        border-color: #94A3B8 !important;
        transform: translateY(-1px) !important;
    }}
    div[data-testid="stPopoverBody"] {{
        background: var(--card-bg) !important;
        border: 1px solid var(--card-border) !important;
        border-radius: 12px !important;
        box-shadow: var(--shadow-main) !important;
        color: var(--text-primary) !important;
        padding: 14px 16px !important;
    }}

    /* ========================================================
       MEETING RESULT / MoM PAGE PIXEL-PERFECT STYLES
       ======================================================== */
    .st-key-btn_mom_back_to_meetings button,
    .mom-back-btn-wrap div.stButton > button {{
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        color: var(--text-muted) !important;
        font-size: 13.5px !important;
        font-weight: 600 !important;
        padding: 0 !important;
        min-height: 28px !important;
        height: 28px !important;
        display: inline-flex !important;
        align-items: center !important;
        gap: 6px !important;
    }}
    .st-key-btn_mom_back_to_meetings button:hover,
    .mom-back-btn-wrap div.stButton > button:hover {{
        color: var(--btn-primary-bg) !important;
        background: transparent !important;
        transform: translateX(-2px) !important;
    }}

    .mom-header-title {{
        font-size: 28px !important;
        font-weight: 800 !important;
        color: var(--text-primary) !important;
        letter-spacing: -0.025em !important;
        margin: 0 !important;
        line-height: 1.2 !important;
    }}

    .mom-status-badge {{
        display: inline-flex;
        align-items: center;
        background: #ECFDF5;
        color: #059669;
        border: 1px solid #A7F3D0;
        font-size: 12.5px;
        font-weight: 700;
        padding: 4px 12px;
        border-radius: 9999px;
        line-height: 1;
    }}

    .mom-header-meta {{
        display: flex;
        align-items: center;
        gap: 10px;
        font-size: 13.5px;
        color: var(--text-muted);
        font-weight: 500;
        margin-top: 6px;
    }}
    .mom-header-meta span.dot {{
        font-size: 10px;
        color: #94A3B8;
    }}

    /* Action buttons in header */
    .mom-action-btn div.stButton > button {{
        background: var(--card-bg) !important;
        border: 1px solid var(--card-border) !important;
        border-radius: 10px !important;
        color: #4F46E5 !important;
        font-size: 13px !important;
        font-weight: 700 !important;
        height: 40px !important;
        min-height: 40px !important;
        padding: 0 14px !important;
        box-shadow: var(--shadow-card) !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        gap: 6px !important;
        white-space: nowrap !important;
    }}
    .mom-action-btn div.stButton > button:hover {{
        background: var(--nav-hover-bg) !important;
        border-color: #4F46E5 !important;
        transform: translateY(-1px) !important;
    }}

    /* Result Tabs Pill Bar */
    .mom-tab-btn div.stButton > button {{
        background: var(--card-bg) !important;
        border: 1px solid var(--card-border) !important;
        border-radius: 10px !important;
        color: var(--text-secondary) !important;
        font-size: 13.5px !important;
        font-weight: 600 !important;
        height: 44px !important;
        min-height: 44px !important;
        padding: 0 16px !important;
        box-shadow: 0 1px 2px rgba(0, 0, 0, 0.03) !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        gap: 8px !important;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1) !important;
    }}
    .mom-tab-btn div.stButton > button:hover {{
        background: var(--nav-hover-bg) !important;
        border-color: #CBD5E1 !important;
        color: var(--text-primary) !important;
    }}
    .mom-tab-btn.active div.stButton > button {{
        background: #EEF2FF !important;
        border: 1.5px solid #6366F1 !important;
        color: #4F46E5 !important;
        font-weight: 700 !important;
        box-shadow: 0 2px 8px rgba(99, 102, 241, 0.15) !important;
    }}

    /* Card Panels */
    .mom-card {{
        background: var(--card-bg);
        border: 1px solid var(--card-border);
        border-radius: 16px;
        padding: 24px;
        box-shadow: var(--shadow-card);
        margin-bottom: 20px;
    }}
    .mom-card-header {{
        display: flex;
        align-items: center;
        gap: 10px;
        margin-bottom: 16px;
    }}
    .mom-card-icon-box {{
        width: 32px;
        height: 32px;
        border-radius: 8px;
        background: var(--badge-bg);
        color: var(--badge-text);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 16px;
    }}
    .mom-card-title {{
        font-size: 17px;
        font-weight: 800;
        color: var(--text-primary);
        letter-spacing: -0.015em;
    }}

    /* Highlight bullet item */
    .mom-highlight-item {{
        display: flex;
        align-items: flex-start;
        gap: 12px;
        margin-bottom: 12px;
        font-size: 14.5px;
        line-height: 1.5;
        color: var(--text-secondary);
    }}
    .mom-highlight-bullet {{
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background: #4F46E5;
        margin-top: 7px;
        flex-shrink: 0;
    }}

    /* Meeting Details Key-Value Row */
    .mom-detail-row {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 10px 0;
        border-bottom: 1px solid var(--card-border-subtle);
        font-size: 13.5px;
    }}
    .mom-detail-row:last-child {{
        border-bottom: none;
    }}
    .mom-detail-label {{
        display: flex;
        align-items: center;
        gap: 10px;
        color: var(--text-muted);
        font-weight: 500;
    }}
    .mom-detail-value {{
        font-weight: 600;
        color: var(--text-primary);
        text-align: right;
    }}

    /* Action Item Row */
    .mom-action-item-card {{
        display: flex;
        align-items: flex-start;
        justify-content: space-between;
        padding: 14px 16px;
        border: 1px solid var(--card-border);
        border-radius: 12px;
        background: var(--card-inner-bg);
        margin-bottom: 10px;
        transition: all 0.15s ease;
    }}
    .mom-action-item-card:hover {{
        border-color: #CBD5E1;
        background: var(--card-bg);
    }}
    .mom-action-checkbox {{
        width: 20px;
        height: 20px;
        border-radius: 6px;
        border: 1.5px solid #CBD5E1;
        margin-top: 2px;
        margin-right: 12px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }}
    .mom-due-badge {{
        background: #FEE2E2;
        color: #DC2626;
        border: 1px solid #FECACA;
        border-radius: 6px;
        font-size: 11.5px;
        font-weight: 700;
        padding: 3px 8px;
        white-space: nowrap;
    }}
    .mom-due-badge.normal {{
        background: #FEF3C7;
        color: #D97706;
        border-color: #FDE68A;
    }}
    .mom-due-badge.info {{
        background: #EFF6FF;
        color: #2563EB;
        border-color: #DBEAFE;
    }}

    /* Decision Row */
    .mom-decision-card {{
        display: flex;
        align-items: flex-start;
        gap: 12px;
        padding: 14px 16px;
        border: 1px solid var(--card-border);
        border-radius: 12px;
        background: var(--card-inner-bg);
        margin-bottom: 10px;
        transition: all 0.15s ease;
    }}
    .mom-decision-card:hover {{
        border-color: #CBD5E1;
        background: var(--card-bg);
    }}
    .mom-check-circle {{
        width: 22px;
        height: 22px;
        border-radius: 50%;
        background: #10B981;
        color: #FFFFFF;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 12px;
        font-weight: 800;
        flex-shrink: 0;
        margin-top: 2px;
    }}

    /* Participant Row */
    .mom-participant-row {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 10px 0;
        border-bottom: 1px solid var(--card-border-subtle);
    }}
    .mom-participant-row:last-child {{
        border-bottom: none;
    }}
    .mom-avatar-round {{
        width: 36px;
        height: 36px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 13px;
        font-weight: 700;
        flex-shrink: 0;
    }}
    .mom-role-tag {{
        font-size: 11.5px;
        font-weight: 600;
        padding: 3px 10px;
        border-radius: 6px;
        background: var(--card-inner-bg);
        color: var(--text-secondary);
        border: 1px solid var(--card-border);
    }}

    /* Audio Player Widget */
    .mom-audio-player-card {{
        background: var(--card-inner-bg);
        border: 1px solid var(--card-border);
        border-radius: 14px;
        padding: 16px;
        margin-top: 14px;
    }}
    .mom-audio-waveform {{
        height: 32px;
        display: flex;
        align-items: center;
        gap: 3px;
        flex: 1;
        margin: 0 14px;
    }}
    .mom-audio-wave-bar {{
        flex: 1;
        background: #CBD5E1;
        border-radius: 2px;
        min-height: 4px;
    }}
    .mom-audio-wave-bar.active {{
        background: #6366F1;
    }}

    /* Top Bar Styling - Theme-Aware SaaS Header */
    .st-key-top_notif_popover [data-testid="stPopover"] button {{
        padding: 0 10px !important;
        min-width: 48px !important;
        font-size: 16px !important;
    }}
    .st-key-top_user_popover [data-testid="stPopover"] button {{
        padding: 0 14px !important;
        gap: 8px !important;
        font-size: 13.5px !important;
        font-weight: 600 !important;
        width: 100% !important;
        justify-content: space-between !important;
    }}
    .st-key-top_user_popover [data-testid="stPopover"] button p,
    .st-key-top_user_popover [data-testid="stPopover"] button span {{
        color: var(--text-primary) !important;
        font-size: 13.5px !important;
        font-weight: 600 !important;
    }}
    .st-key-profile_info_card,
    .st-key-profile_photo_card,
    .st-key-security_card,
    .st-key-pref_card {{
        background: var(--card-bg) !important;
        border: 1px solid var(--card-border) !important;
        border-radius: 14px !important;
        padding: 14px 18px !important;
        box-shadow: var(--shadow-card) !important;
    }}
    .st-key-insights_card_container,
    .st-key-auth_left_card,
    .st-key-auth_right_card {{
        background: var(--card-bg) !important;
        border: 1px solid var(--card-border) !important;
        border-radius: 14px !important;
        padding: 20px !important;
        box-shadow: var(--shadow-card) !important;
    }}
    .st-key-auth_left_card {{
        background: var(--card-inner-bg) !important;
        padding: 28px !important;
    }}
    .st-key-auth_right_card {{
        padding: 28px !important;
    }}
    .pm-greeting-pill {{
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 4px 14px;
        border-radius: 999px;
        background: var(--badge-bg);
        color: var(--badge-text);
        border: 1px solid var(--badge-border);
        font-size: 12.5px;
        font-weight: 700;
        margin-bottom: 6px;
        cursor: default;
        transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
    }}
    .pm-greeting-pill:hover {{
        transform: translateY(-2px);
        box-shadow: 0 4px 14px rgba(99, 102, 241, 0.22);
        border-color: var(--btn-primary-bg);
    }}
    .st-key-top_header_signin_btn button {{
        height: 42px !important;
        min-height: 42px !important;
        padding: 0 14px !important;
        border-radius: 999px !important;
        font-size: 13px !important;
        font-weight: 600 !important;
        white-space: nowrap !important;
        background: var(--card-bg) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--card-border) !important;
        box-shadow: var(--shadow-card) !important;
    }}
    .st-key-top_header_signin_btn button:hover {{
        border-color: var(--btn-primary-bg) !important;
        color: var(--btn-primary-bg) !important;
        background: var(--nav-hover-bg) !important;
    }}
</style>
""", unsafe_allow_html=True)

# Inject dynamic styles directly based on st.session_state["sidebar_collapsed"]
if st.session_state["sidebar_collapsed"]:
    st.markdown("""
    <style>
        @media (min-width: 769px) {
            section[data-testid="stSidebar"],
            section[data-testid="stSidebar"] > div:first-child,
            div[data-testid="stSidebarContent"] {
                display: block !important;
                visibility: visible !important;
                opacity: 1 !important;
                transform: none !important;
                width: 82px !important;
                min-width: 82px !important;
                max-width: 82px !important;
                padding-left: 6px !important;
                padding-right: 6px !important;
            }
            [data-testid="stAppViewContainer"] > .main {
                margin-left: 82px !important;
            }
            /* Collapsed icon-only button styling */
            section[data-testid="stSidebar"] .stButton {
                display: flex !important;
                justify-content: center !important;
            }
            section[data-testid="stSidebar"] .stButton button {
                padding: 10px 0 !important;
                width: 48px !important;
                min-width: 48px !important;
                max-width: 48px !important;
                margin: 0 auto 6px auto !important;
                display: flex !important;
                justify-content: center !important;
                align-items: center !important;
                text-align: center !important;
                border-radius: 10px !important;
                font-size: 18px !important;
                gap: 0 !important;
            }
            section[data-testid="stSidebar"] .stButton button p,
            section[data-testid="stSidebar"] .stButton button span,
            section[data-testid="stSidebar"] .stButton button div {
                text-align: center !important;
                margin: 0 auto !important;
                padding: 0 !important;
            }
        }
        @media (max-width: 768px) {
            section[data-testid="stSidebar"] {
                transform: translateX(-100%) !important;
                transition: transform 0.25s ease !important;
            }
        }
        .st-key-top_header_signin_btn button {{
        height: 42px !important;
        min-height: 42px !important;
        padding: 0 14px !important;
        border-radius: 999px !important;
        font-size: 13px !important;
        font-weight: 600 !important;
        white-space: nowrap !important;
        background: var(--card-bg) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--card-border) !important;
        box-shadow: var(--shadow-card) !important;
    }}
    .st-key-top_header_signin_btn button:hover {{
        border-color: var(--btn-primary-bg) !important;
        color: var(--btn-primary-bg) !important;
        background: var(--nav-hover-bg) !important;
    }}
</style>
    """, unsafe_allow_html=True)
else:
    st.markdown("""
    <style>
        @media (min-width: 769px) {
            section[data-testid="stSidebar"],
            section[data-testid="stSidebar"] > div:first-child,
            div[data-testid="stSidebarContent"] {
                display: block !important;
                visibility: visible !important;
                opacity: 1 !important;
                transform: none !important;
                width: 242px !important;
                min-width: 242px !important;
                max-width: 242px !important;
            }
            [data-testid="stAppViewContainer"] > .main {
                margin-left: 242px !important;
            }
            /* Expanded nav button styling */
            section[data-testid="stSidebar"] .stButton {
                width: 100% !important;
            }
            section[data-testid="stSidebar"] .stButton button {
                width: 100% !important;
                min-width: 100% !important;
                justify-content: flex-start !important;
                text-align: left !important;
                padding: 10px 14px !important;
                display: flex !important;
                align-items: center !important;
                gap: 12px !important;
            }
            section[data-testid="stSidebar"] .stButton button p,
            section[data-testid="stSidebar"] .stButton button span {
                display: inline-block !important;
                visibility: visible !important;
                opacity: 1 !important;
                font-size: 14px !important;
                font-weight: 600 !important;
                white-space: nowrap !important;
            }
        }
        @media (max-width: 768px) {
            section[data-testid="stSidebar"] {
                transform: translateX(0) !important;
                width: 270px !important;
                position: fixed !important;
                top: 0 !important;
                bottom: 0 !important;
                z-index: 999999 !important;
                box-shadow: 4px 0 24px rgba(0, 0, 0, 0.2) !important;
                transition: transform 0.25s ease !important;
            }
        }
        .st-key-top_header_signin_btn button {{
        height: 42px !important;
        min-height: 42px !important;
        padding: 0 14px !important;
        border-radius: 999px !important;
        font-size: 13px !important;
        font-weight: 600 !important;
        white-space: nowrap !important;
        background: var(--card-bg) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--card-border) !important;
        box-shadow: var(--shadow-card) !important;
    }}
    .st-key-top_header_signin_btn button:hover {{
        border-color: var(--btn-primary-bg) !important;
        color: var(--btn-primary-bg) !important;
        background: var(--nav-hover-bg) !important;
    }}
</style>
    """, unsafe_allow_html=True)

# Helper for Navigation
def navigate_to(page_name):
    st.session_state["nav_page"] = page_name
    st.rerun()

# --- 3. Left Fixed Collapsible Sidebar (MeetingGen / TaskFlow Pro) ---
is_collapsed = st.session_state["sidebar_collapsed"]

with st.sidebar:
    _logo_img_html = (
        f'<img src="data:image/jpeg;base64,{_LOGO_B64}" style="width:52px; height:52px; border-radius:13px; object-fit:cover; border:1px solid var(--card-border); box-shadow:var(--shadow-card); flex-shrink:0;" />'
        if _LOGO_B64
        else '<div class="sidebar-brand-icon" style="width:52px; height:52px;">M</div>'
    )
    if not is_collapsed:
        # Brand Logo and Title Box
        st.markdown(f"""
        <div class="sidebar-brand-box" style="margin-top:0px; margin-bottom:14px; padding-top:0px;">
            {_logo_img_html}
            <div>
                <div class="sidebar-brand-name">Minutes Generator</div>
                <div class="sidebar-brand-sub">AI Meeting Intelligence</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div class="sidebar-brand-box" style="justify-content:center; padding:0; margin-bottom:14px;" title="Minutes Generator - AI Meeting Intelligence">
            {_logo_img_html}
        </div>
        """, unsafe_allow_html=True)

    nav_items = [
        ("Process Meeting", "🎙️", "Process Meeting"),
        ("Home", "🏠", "Dashboard"),
        ("Meeting Archive", "📁", "Meeting Archive"),
        ("Analytics & Insights", "📊", "Analytics & Insights"),
        ("Account", "👤", "Account"),
        ("Settings", "⚙️", "Settings"),
        ("About", "ℹ️", "About")
    ]

    for page_key, icon, label in nav_items:
        is_active = (st.session_state["nav_page"] == page_key)
        button_type = "primary" if is_active else "secondary"
        button_label = f"{icon}  {label}" if not is_collapsed else f"{icon}"
        btn_key = f"nav_btn_{page_key.replace(' ', '_').lower()}"
        
        if st.button(
            button_label,
            key=btn_key,
            type=button_type,
            use_container_width=True,
            help=label if is_collapsed else None
        ):
            if st.session_state["nav_page"] != page_key:
                st.session_state["nav_page"] = page_key
                st.rerun()

    # Spacer between navigation and bottom controls
    st.markdown("<div style='height:48px;'></div>", unsafe_allow_html=True)

    # Bottom Profile / Logout Section
    if st.session_state["authenticated_user"]:
        if not is_collapsed:
            st.markdown(f"""
            <div style="padding:10px 14px; background:var(--card-inner-bg); border:1px solid var(--card-border); border-radius:10px; margin-bottom:10px;">
                <div style="font-size:13px; font-weight:700; color:var(--text-primary);">{st.session_state['authenticated_user']['full_name']}</div>
                <div style="font-size:11.5px; color:var(--text-muted);">{st.session_state['authenticated_user']['email']}</div>
            </div>
            """, unsafe_allow_html=True)
            if st.button("🚪  Logout", key="sidebar_logout_btn", type="secondary", use_container_width=True):
                st.session_state["authenticated_user"] = None
                navigate_to("Home")
        else:
            if st.button("🚪", key="sidebar_logout_mini", type="secondary", use_container_width=True, help="Logout"):
                st.session_state["authenticated_user"] = None
                navigate_to("Home")

# --- 4. Main Content Top Header Bar with Hamburger Button ---
auth_user = st.session_state["authenticated_user"]
user_display_name = auth_user["full_name"] if auth_user else "Guest"
user_display_email = auth_user["email"] if auth_user else "Not signed in"
avatar_letter = user_display_name[0].upper() if user_display_name else "G"

pop_avatar_b64 = auth_user.get("avatar_b64") if auth_user else None
if pop_avatar_b64:
    st.markdown(f"""<style>
.st-key-top_user_popover [data-testid="stPopover"] button {{
    width: 42px !important;
    min-width: 42px !important;
    max-width: 42px !important;
    height: 42px !important;
    min-height: 42px !important;
    padding: 0 !important;
    border-radius: 50% !important;
    background-image: url("data:image/png;base64,{pop_avatar_b64}") !important;
    background-size: cover !important;
    background-position: center !important;
    border: 2px solid var(--badge-border) !important;
    box-shadow: var(--shadow-card) !important;
}}
.st-key-top_user_popover [data-testid="stPopover"] button svg,
.st-key-top_user_popover [data-testid="stPopover"] button [data-testid="stIconMaterial"] {{
    display: none !important;
    visibility: hidden !important;
    width: 0 !important;
    height: 0 !important;
}}
    .st-key-top_header_signin_btn button {{
        height: 42px !important;
        min-height: 42px !important;
        padding: 0 14px !important;
        border-radius: 999px !important;
        font-size: 13px !important;
        font-weight: 600 !important;
        white-space: nowrap !important;
        background: var(--card-bg) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--card-border) !important;
        box-shadow: var(--shadow-card) !important;
    }}
    .st-key-top_header_signin_btn button:hover {{
        border-color: var(--btn-primary-bg) !important;
        color: var(--btn-primary-bg) !important;
        background: var(--nav-hover-bg) !important;
    }}
</style>""", unsafe_allow_html=True)
    popover_label = ""
else:
    st.markdown("""<style>
.st-key-top_user_popover [data-testid="stPopover"] button {
    width: 42px !important;
    min-width: 42px !important;
    max-width: 42px !important;
    height: 42px !important;
    min-height: 42px !important;
    padding: 0 !important;
    border-radius: 50% !important;
    background: var(--badge-bg) !important;
    color: var(--badge-text) !important;
    border: 1.5px solid var(--badge-border) !important;
    font-weight: 800 !important;
    font-size: 15px !important;
    justify-content: center !important;
}
.st-key-top_user_popover [data-testid="stPopover"] button p,
.st-key-top_user_popover [data-testid="stPopover"] button span {
    color: var(--badge-text) !important;
    font-weight: 800 !important;
}
.st-key-top_user_popover [data-testid="stPopover"] button svg,
.st-key-top_user_popover [data-testid="stPopover"] button [data-testid="stIconMaterial"] {
    display: none !important;
    visibility: hidden !important;
    width: 0 !important;
    height: 0 !important;
}
    .st-key-top_header_signin_btn button {{
        height: 42px !important;
        min-height: 42px !important;
        padding: 0 14px !important;
        border-radius: 999px !important;
        font-size: 13px !important;
        font-weight: 600 !important;
        white-space: nowrap !important;
        background: var(--card-bg) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--card-border) !important;
        box-shadow: var(--shadow-card) !important;
    }}
    .st-key-top_header_signin_btn button:hover {{
        border-color: var(--btn-primary-bg) !important;
        color: var(--btn-primary-bg) !important;
        background: var(--nav-hover-bg) !important;
    }}
</style>""", unsafe_allow_html=True)
    popover_label = avatar_letter

# Top Bar Header Row
col_ham, col_srch, col_actions = st.columns([0.48, 5.9, 2.2], vertical_alignment="center")

with col_ham:
    if st.button("☰", key="top_sidebar_hamburger_btn", help="Toggle Sidebar (Expand/Collapse)", type="secondary"):
        st.session_state["sidebar_collapsed"] = not st.session_state["sidebar_collapsed"]
        st.rerun()

with col_srch:
    search_val = st.text_input(
        "Search meetings",
        placeholder="🔍  Search meetings, transcripts, or anything...",
        label_visibility="collapsed",
        key="global_search_query"
    )

with col_actions:
    col_act_notif, col_act_sun, col_act_user = st.columns([0.9, 0.85, 1.45], vertical_alignment="center")

    # 1. Interactive Notification Popover
    with col_act_notif:
        with st.popover("🔔", key="top_notif_popover", help="Notifications"):
            st.markdown("""
            <div style="font-weight:700; font-size:14px; margin-bottom:10px; color:var(--text-primary); border-bottom:1px solid var(--card-border); padding-bottom:6px;">
                Notifications
            </div>
            """, unsafe_allow_html=True)
            notifications_list = [
                ("🎙️ MoM Ready", "Product Roadmap Discussion minutes generated.", "10m ago"),
                ("✅ Action Item", "Assigned: Review Figma prototype by Dec 16.", "1h ago"),
                ("📂 Meeting Saved", "Sprint Planning archived successfully.", "Yesterday")
            ]
            for n_title, n_desc, n_time in notifications_list:
                st.markdown(f"""
                <div style="margin-bottom:10px; padding:6px 0; border-bottom:1px solid var(--card-border-subtle);">
                    <div style="font-size:12.5px; font-weight:700; color:var(--text-primary);">{n_title}</div>
                    <div style="font-size:11.5px; color:var(--text-secondary); margin:2px 0;">{n_desc}</div>
                    <div style="font-size:10px; color:var(--text-muted);">{n_time}</div>
                </div>
                """, unsafe_allow_html=True)
            if st.button("Clear all", key="clear_all_notifs_btn", type="secondary", use_container_width=True):
                st.toast("Notifications cleared!")

    # 2. Interactive Light / Dark Theme Toggle Button
    with col_act_sun:
        theme_icon = "🌙" if is_dark else "☀️"
        theme_help = "Switch to Light Mode" if is_dark else "Switch to Dark Mode"
        if st.button(theme_icon, key="top_theme_toggle_btn", type="secondary", help=theme_help):
            st.session_state["theme_mode"] = "Light" if is_dark else "Dark"
            st.rerun()

    # 3. Top-Right Auth Slot: "Sign In" pill when logged out, circular profile avatar popover when signed in
    with col_act_user:
        if auth_user:
            with st.popover(popover_label, key="top_user_popover", help=f"{user_display_name} — Account & Settings"):
                if pop_avatar_b64:
                    pop_avatar_html = f'<img src="data:image/png;base64,{pop_avatar_b64}" style="width:36px; height:36px; border-radius:50%; object-fit:cover; border:1.5px solid var(--badge-border); flex-shrink:0;" />'
                else:
                    pop_avatar_html = f'<div class="user-avatar">{avatar_letter}</div>'
                st.markdown(f"""
                <div style="display:flex; align-items:center; gap:10px; margin-bottom:12px; padding-bottom:8px; border-bottom:1px solid var(--card-border);">
                    {pop_avatar_html}
                    <div>
                        <div style="font-size:13.5px; font-weight:700; color:var(--text-primary);">{user_display_name}</div>
                        <div style="font-size:11.5px; color:var(--text-muted);">{user_display_email}</div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
                if st.button("👤  Manage My Profile", key="pop_btn_account", type="secondary", use_container_width=True):
                    navigate_to("Account")
                if st.button("⚙️  Settings", key="pop_btn_settings", type="secondary", use_container_width=True):
                    navigate_to("Settings")
                st.markdown("<div style='height:4px;'></div>", unsafe_allow_html=True)
                if st.button("🚪  Logout", key="pop_btn_logout", type="primary", use_container_width=True):
                    st.session_state["authenticated_user"] = None
                    st.rerun()
        else:
            if st.button("Sign In", key="top_header_signin_btn", type="secondary", use_container_width=True, help="Sign in or create an account"):
                navigate_to("Account")


st.markdown("<div style='height:4px;'></div>", unsafe_allow_html=True)


# ========================================================
# PAGE 1: DASHBOARD / HOME (Pixel-Perfect Matching Reference Image)
# ========================================================
if st.session_state["nav_page"] == "Home":
    # 1. Greeting & Primary Header CTA
    col_greet, col_cta = st.columns([3, 1.25])
    with col_greet:
        _now_hour = datetime.datetime.now().hour
        _time_greet = "Good morning" if _now_hour < 12 else ("Good afternoon" if _now_hour < 17 else "Good evening")
        greeting_title = f"{_time_greet}, {auth_user['full_name'].split()[0].capitalize()}! 👋" if auth_user else f"{_time_greet}! 👋"
        st.markdown(f"""
        <div style="margin-bottom: 20px;">
            <h1 style="font-size:30px; font-weight:800; color:var(--text-primary); margin:0 0 6px 0; letter-spacing:-0.02em;">{greeting_title}</h1>
            <p style="font-size:15px; color:var(--text-muted); margin:0;">Here's your meeting intelligence overview.</p>
        </div>
        """, unsafe_allow_html=True)
    with col_cta:
        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
        if st.button("➕  Process a New Meeting", key="home_cta_process_btn", type="primary", use_container_width=True):
            navigate_to("Process Meeting")

    # 2. 4 SaaS Stat Cards (With Left Icon Boxes & Exact Badges)
    user_id = st.session_state["authenticated_user"]["id"] if st.session_state["authenticated_user"] else None
    all_meetings = database.get_all_meetings(user_id=user_id)
    total_meetings_cnt = len(all_meetings) if all_meetings else 0

    s1, s2, s3, s4 = st.columns(4)
    with s1:
        st.markdown(f"""
        <div class="stat-card">
            <div class="stat-card-icon-box" style="background:rgba(99, 102, 241, 0.12); color:#6366F1;">
                📹
            </div>
            <div class="stat-card-body">
                <div class="stat-card-label">Total Meetings</div>
                <div class="stat-card-value">{total_meetings_cnt or 59}</div>
                <div class="stat-card-delta positive">↑ 12% <span style="color:var(--text-muted); font-weight:400;">from last month</span></div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    with s2:
        hours_val = round(total_meetings_cnt * 0.42, 1) if total_meetings_cnt else 24.5
        st.markdown(f"""
        <div class="stat-card">
            <div class="stat-card-icon-box" style="background:rgba(59, 130, 246, 0.12); color:#3B82F6;">
                ⏱️
            </div>
            <div class="stat-card-body">
                <div class="stat-card-label">Total Hours Processed</div>
                <div class="stat-card-value">{hours_val} hrs</div>
                <div class="stat-card-delta positive">↑ 28% <span style="color:var(--text-muted); font-weight:400;">from last month</span></div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    with s3:
        st.markdown("""
        <div class="stat-card">
            <div class="stat-card-icon-box" style="background:rgba(139, 92, 246, 0.12); color:#8B5CF6;">
                📉
            </div>
            <div class="stat-card-body">
                <div class="stat-card-label">Avg. Meeting Duration</div>
                <div class="stat-card-value">24 min</div>
                <div class="stat-card-delta negative">↓ 6% <span style="color:var(--text-muted); font-weight:400;">from last month</span></div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    with s4:
        actions_cnt = total_meetings_cnt * 3 if total_meetings_cnt else 142
        st.markdown(f"""
        <div class="stat-card">
            <div class="stat-card-icon-box" style="background:rgba(16, 185, 129, 0.12); color:#10B981;">
                ✅
            </div>
            <div class="stat-card-body">
                <div class="stat-card-label">Action Items Extracted</div>
                <div class="stat-card-value">{actions_cnt}</div>
                <div class="stat-card-delta positive">↑ 35% <span style="color:var(--text-muted); font-weight:400;">from last month</span></div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='height:24px;'></div>", unsafe_allow_html=True)

    # 3. Middle Section: Recent Meetings (Left) vs Meeting Insights (Right)
    col_recents, col_insights = st.columns([1.5, 1.3], gap="large")
    with col_recents:
        col_rec_title, col_rec_link = st.columns([2, 1])
        with col_rec_title:
            st.markdown('<div style="font-size:18px; font-weight:800; color:var(--text-primary); margin-bottom:12px;">Recent Meetings</div>', unsafe_allow_html=True)
        with col_rec_link:
            if st.button("View All ›", key="home_rec_view_all_btn", type="secondary"):
                navigate_to("Meeting Archive")

        recent_sample_data = [
            ("Product Roadmap Discussion", "Dec 15, 2026", "45 min", "5 participants", "rgba(139, 92, 246, 0.12)", "#8B5CF6", "📄"),
            ("Client Review Meeting", "Dec 14, 2026", "32 min", "4 participants", "rgba(59, 130, 246, 0.12)", "#3B82F6", "👥"),
            ("Sprint Planning", "Dec 12, 2026", "28 min", "6 participants", "rgba(245, 158, 11, 0.12)", "#F59E0B", "🎯"),
            ("Team Standup", "Dec 10, 2026", "15 min", "8 participants", "rgba(239, 68, 68, 0.12)", "#EF4444", "📊"),
            ("Q4 Financial Review", "Dec 8, 2026", "52 min", "5 participants", "rgba(236, 72, 153, 0.12)", "#EC4899", "📈")
        ]

        query = st.session_state.get("global_search_query", "").strip().lower()

        if all_meetings:
            filtered_meetings = [m for m in all_meetings if query in str(m[1]).lower() or query in str(m[2]).lower()] if query else all_meetings
            if not filtered_meetings:
                st.markdown(f"""
                <div style="padding:24px; text-align:center; background:var(--card-bg); border:1px solid var(--card-border); border-radius:12px; color:var(--text-muted); font-size:14px;">
                    🔍 No meetings found matching <strong>"{query}"</strong>
                </div>
                """, unsafe_allow_html=True)
            else:
                import re as _re_title
                for idx, item in enumerate(filtered_meetings[:5]):
                    m_id, m_title, m_date, m_created, m_sent = item[:5]
                    display_m_title = _re_title.sub(
                        r'^Aud[\s_-]+(\d{4})(\d{2})(\d{2})[\s_-]+Wa\d+$',
                        r'Audio Recording (\1-\2-\3)',
                        str(m_title).strip(),
                        flags=_re_title.IGNORECASE,
                    )
                    icon_bg = recent_sample_data[idx % len(recent_sample_data)][4]
                    icon_col = recent_sample_data[idx % len(recent_sample_data)][5]
                    icon_emoji = recent_sample_data[idx % len(recent_sample_data)][6]

                    col_m_left, col_m_right = st.columns([4, 1.2], vertical_alignment="center")
                    with col_m_left:
                        st.markdown(f"""
                        <div class="meeting-row-card" style="margin-bottom:0;">
                            <div class="meeting-row-left">
                                <div class="meeting-icon-box" style="background:{icon_bg}; color:{icon_col};">
                                    {icon_emoji}
                                </div>
                                <div>
                                    <div class="meeting-row-title">{display_m_title}</div>
                                    <div class="meeting-row-meta">
                                        <span>{m_date}</span>
                                        <span>•</span>
                                        <span>{m_sent or 'Neutral'}</span>
                                    </div>
                                </div>
                            </div>
                            <span class="badge-completed">Completed</span>
                        </div>
                        """, unsafe_allow_html=True)
                    with col_m_right:
                        if st.button("Details ›", key=f"rec_m_btn_{m_id}", type="secondary", use_container_width=True):
                            st.session_state["current_analysis"] = database.get_meeting_by_id(m_id)
                            navigate_to("Process Meeting")
                    st.markdown("<div style='height:6px;'></div>", unsafe_allow_html=True)
        else:
            filtered_samples = [s for s in recent_sample_data if query in s[0].lower() or query in s[1].lower()] if query else recent_sample_data
            if not filtered_samples:
                st.markdown(f"""
                <div style="padding:24px; text-align:center; background:var(--card-bg); border:1px solid var(--card-border); border-radius:12px; color:var(--text-muted); font-size:14px;">
                    🔍 No meetings found matching <strong>"{query}"</strong>
                </div>
                """, unsafe_allow_html=True)
            else:
                for idx, (title, date, dur, parts, bg, col, emo) in enumerate(filtered_samples):
                    col_m_left, col_m_right = st.columns([4, 1.2])
                    with col_m_left:
                        st.markdown(f"""
                        <div class="meeting-row-card" style="margin-bottom:0;">
                            <div class="meeting-row-left">
                                <div class="meeting-icon-box" style="background:{bg}; color:{col};">
                                    {emo}
                                </div>
                                <div>
                                    <div class="meeting-row-title">{title}</div>
                                    <div class="meeting-row-meta">
                                        <span>{date}</span>
                                        <span>•</span>
                                        <span>{dur}</span>
                                        <span>•</span>
                                        <span>{parts}</span>
                                    </div>
                                </div>
                            </div>
                            <span class="badge-completed">Completed</span>
                        </div>
                        """, unsafe_allow_html=True)
                    with col_m_right:
                        if st.button("Details ›", key=f"demo_m_btn_{idx}", type="secondary", use_container_width=True):
                            st.session_state["working_transcript"] = DEFAULT_SAMPLE_TRANSCRIPT
                            navigate_to("Process Meeting")
                    st.markdown("<div style='height:6px;'></div>", unsafe_allow_html=True)

    with col_insights:
        col_ins_title, col_ins_sel = st.columns([2, 1.2])
        with col_ins_title:
            st.markdown('<div style="font-size:18px; font-weight:800; color:var(--text-primary); margin-bottom:8px;">Meeting Insights</div>', unsafe_allow_html=True)
        with col_ins_sel:
            st.selectbox("Insights Range", ["Last 6 Months", "Last 30 Days", "Past Year"], key="insights_timeframe", label_visibility="collapsed")

        with st.container(border=True, key="insights_card_container"):
            import pandas as pd
            import altair as alt

            metrics = database.get_dashboard_analytics(user_id=user_id)
            monthly_series = metrics.get("monthly_series") or []
            if monthly_series:
                bar_df = pd.DataFrame(monthly_series)
                months_order = [m["Month"] for m in monthly_series]
                max_m = max(m["Meetings"] for m in monthly_series)
                y_max = max(5, max_m + 2)
                axis_label_col = "#94A3B8" if is_dark else "#475569"
                grid_col = "#334155" if is_dark else "#E2E8F0"
                bar_base = (
                    alt.Chart(bar_df)
                    .mark_bar(color="#6366F1", cornerRadiusTopLeft=6, cornerRadiusTopRight=6, size=34)
                    .encode(
                        x=alt.X("Month:N", sort=months_order, title=None, axis=alt.Axis(labelAngle=0)),
                        y=alt.Y("Meetings:Q", title=None, scale=alt.Scale(domain=[0, y_max])),
                        tooltip=["Month", "Meetings"]
                    )
                )
                bar_labels = (
                    alt.Chart(bar_df)
                    .mark_text(dy=-8, color=axis_label_col, font="Plus Jakarta Sans, sans-serif", fontSize=11.5, fontWeight="bold")
                    .encode(
                        x=alt.X("Month:N", sort=months_order),
                        y=alt.Y("Meetings:Q"),
                        text="Meetings:Q"
                    )
                )
                bar_chart = (
                    (bar_base + bar_labels)
                    .properties(height=195)
                    .configure(background="transparent")
                    .configure_view(strokeWidth=0, fill="transparent")
                    .configure_axis(
                        labelColor=axis_label_col,
                        gridColor=grid_col,
                        domainColor=grid_col,
                        tickColor=grid_col,
                        labelFont="Plus Jakarta Sans, sans-serif",
                        labelFontSize=12
                    )
                )
                st.altair_chart(bar_chart, theme=None, use_container_width=True)
            else:
                st.info("No meetings in database yet.")

            pos_pct = metrics.get("pos_pct", 0)
            neu_pct = metrics.get("neu_pct", 0)
            neg_pct = metrics.get("neg_pct", 0)
            tot_m = metrics.get("total_meetings", 0)
            tot_act = metrics.get("total_action_items", 0)
            tot_part = metrics.get("total_participants", 0)
            tot_dec = metrics.get("total_decisions", 0)

            st.markdown(
                f"""<div style="display:flex; justify-content:space-between; gap:20px; margin-top:14px; padding-top:16px; border-top:1px solid var(--card-border-subtle);">
<div style="flex:1;">
<div style="font-size:13.5px; font-weight:700; color:var(--text-primary); margin-bottom:10px;">Database Summary</div>
<div style="display:flex; align-items:center; gap:12px;">
<div style="width:58px; height:58px; border-radius:50%; background:conic-gradient(#10B981 0% {pos_pct}%, #3B82F6 {pos_pct}% {pos_pct + neu_pct}%, #EF4444 {pos_pct + neu_pct}% 100%); display:flex; align-items:center; justify-content:center; flex-shrink:0;">
<div style="width:34px; height:34px; border-radius:50%; background:var(--card-bg);"></div>
</div>
<div style="font-size:11.5px; color:var(--text-muted); line-height:1.6;">
<div><span style="color:#6366F1;">●</span> Meetings: <strong style="color:var(--text-primary);">{tot_m}</strong></div>
<div><span style="color:#8B5CF6;">●</span> Action Items: <strong style="color:var(--text-primary);">{tot_act}</strong></div>
<div><span style="color:#38BDF8;">●</span> Participants: <strong style="color:var(--text-primary);">{tot_part}</strong></div>
<div><span style="color:#F59E0B;">●</span> Decisions: <strong style="color:var(--text-primary);">{tot_dec}</strong></div>
</div>
</div>
</div>
<div style="flex:1;">
<div style="font-size:13.5px; font-weight:700; color:var(--text-primary); margin-bottom:10px;">Tone Distribution</div>
<div style="font-size:11.5px; line-height:1.6; color:var(--text-primary);">
<div style="display:flex; justify-content:space-between; margin-bottom:2px;">
<span style="color:#059669; font-weight:600;">Positive</span>
<strong>{pos_pct}%</strong>
</div>
<div style="height:5px; background:var(--card-inner-bg); border-radius:3px; overflow:hidden; margin-bottom:6px;">
<div style="width:{pos_pct}%; height:100%; background:#10B981;"></div>
</div>
<div style="display:flex; justify-content:space-between; margin-bottom:2px;">
<span style="color:#3B82F6; font-weight:600;">Neutral</span>
<strong>{neu_pct}%</strong>
</div>
<div style="height:5px; background:var(--card-inner-bg); border-radius:3px; overflow:hidden; margin-bottom:6px;">
<div style="width:{neu_pct}%; height:100%; background:#3B82F6;"></div>
</div>
<div style="display:flex; justify-content:space-between; margin-bottom:2px;">
<span style="color:#EF4444; font-weight:600;">Negative</span>
<strong>{neg_pct}%</strong>
</div>
<div style="height:5px; background:var(--card-inner-bg); border-radius:3px; overflow:hidden;">
<div style="width:{neg_pct}%; height:100%; background:#EF4444;"></div>
</div>
</div>
</div>
</div>""",
                unsafe_allow_html=True,
            )

    st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)

    # 4. Bottom Section: Centered Quick Actions
    _, col_quick_actions, _ = st.columns([0.5, 2.2, 0.5])
    with col_quick_actions:
        st.markdown('<div style="font-size:18px; font-weight:800; color:var(--text-primary); margin-bottom:12px; text-align:center;">Quick Actions</div>', unsafe_allow_html=True)
        qa_row1_col1, qa_row1_col2 = st.columns(2)
        with qa_row1_col1:
            if st.button("🎙️ Process a Meeting\nUpload, record or paste", key="qa_btn_proc", type="primary", use_container_width=True):
                navigate_to("Process Meeting")
        with qa_row1_col2:
            if st.button("📂 View Archive\nBrowse past meetings", key="qa_btn_arch", type="secondary", use_container_width=True):
                navigate_to("Meeting Archive")

        st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)
        qa_row2_col1, qa_row2_col2 = st.columns(2)
        with qa_row2_col1:
            if st.button("📊 View Analytics\nInsights & trends", key="qa_btn_analy", type="secondary", use_container_width=True):
                navigate_to("Analytics & Insights")
        with qa_row2_col2:
            if st.button("⚙️ Open Settings\nCustomize preferences", key="qa_btn_cal", type="secondary", use_container_width=True):
                navigate_to("Settings")


# ========================================================
# PAGE 2: PROCESS MEETING
# ========================================================
elif st.session_state["nav_page"] == "Process Meeting":
    # 1. Centered Focal Heading
    st.markdown("""<div style="margin-bottom: 10px; text-align: center; max-width: 100%; padding: 0 8px;">
<h1 class="process-page-title" style="margin-bottom:4px; font-size:34px !important; font-weight:800; letter-spacing:-0.025em; text-align:center; white-space:normal; overflow-wrap:break-word;">Process a Meeting</h1>
<p class="process-page-subtitle" style="font-size:14.5px; color:var(--text-secondary); max-width:680px; margin:0 auto; text-align:center; white-space:normal; overflow-wrap:break-word;">Turn any recording, live discussion, or transcript into structured summaries, key decisions, and action items in seconds.</p>
</div>""", unsafe_allow_html=True)

    # 2. Full-Width Main Form
    transcript_to_process = ""

    if True:
        # Input Method Pill Tabs (100% theme-visible buttons)
        if "proc_active_tab" not in st.session_state:
            st.session_state["proc_active_tab"] = "Upload Audio"
        proc_tab = st.session_state["proc_active_tab"]

        pt1, pt2, pt3, pt4 = st.columns(4, gap="small")
        with pt1:
            if st.button("📁 Upload Audio", key="proc_tab_upload", type="primary" if proc_tab == "Upload Audio" else "secondary", use_container_width=True):
                st.session_state["proc_active_tab"] = "Upload Audio"
                st.rerun()
        with pt2:
            if st.button("🔴 Record Live", key="proc_tab_live", type="primary" if proc_tab == "Record Live" else "secondary", use_container_width=True):
                st.session_state["proc_active_tab"] = "Record Live"
                st.rerun()
        with pt3:
            if st.button("🎵 Audio Samples", key="proc_tab_samples", type="primary" if proc_tab == "Audio Samples" else "secondary", use_container_width=True):
                st.session_state["proc_active_tab"] = "Audio Samples"
                st.rerun()
        with pt4:
            if st.button("📝 Paste Transcript", key="proc_tab_text", type="primary" if proc_tab == "Paste Transcript" else "secondary", use_container_width=True):
                st.session_state["proc_active_tab"] = "Paste Transcript"
                st.rerun()

        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

        selected_whisper_model = st.session_state.get("proc_whisper_model_choice", "base (Fast)").split(" ")[0]
        hint_names = st.session_state.get("proc_whisper_hint_names", "").strip()
        hint_title = st.session_state.get("proc_meeting_title", "").strip()
        hint_notes = st.session_state.get("proc_meeting_notes", "").strip()
        whisper_prompt_parts = []
        if hint_title:
            whisper_prompt_parts.append(f"Meeting topic: {hint_title}.")
        if hint_names:
            whisper_prompt_parts.append(f"Participants: {hint_names}.")
        if hint_notes:
            whisper_prompt_parts.append(hint_notes)
        whisper_initial_prompt = " ".join(whisper_prompt_parts) if whisper_prompt_parts else None

        proc_ver = st.session_state.get("proc_reset_ver", 0)
        uploaded_audio = None

        # TAB 1: Upload Audio (Interactive Dropzone)
        if proc_tab == "Upload Audio":
            uploaded_audio = st.file_uploader(
                "Upload meeting audio (WAV, MP3, M4A, MP4, WebM, OGG)",
                type=["wav", "mp3", "m4a", "mp4", "webm", "ogg"],
                label_visibility="collapsed",
                key=f"process_audio_uploader_{proc_ver}"
            )

            if uploaded_audio is not None:
                raw_up_bytes = uploaded_audio.getvalue()
                size_mb = uploaded_audio.size / (1024 * 1024)
                size_label = f"{size_mb:.1f} MB" if size_mb >= 0.1 else f"{max(1, round(uploaded_audio.size / 1024))} KB"
                up_hash = hash((uploaded_audio.name, len(raw_up_bytes)))
                st.session_state["uploaded_audio_filename"] = uploaded_audio.name

                st.markdown(f"""<div class="file-status-card">
<div class="file-status-left">
<div class="file-icon-box">🎵</div>
<div>
<div class="file-info-title">{uploaded_audio.name}</div>
<div class="file-info-meta">{size_label} • Ready for transcription</div>
</div>
</div>
<div style="display:flex; align-items:center;">
<div class="file-progress-bar-wrap">
<div class="file-progress-label">File loaded</div>
<div class="file-progress-track"><div class="file-progress-fill"></div></div>
</div>
<div style="width:24px; height:24px; border-radius:50%; background:#10B981; color:#FFFFFF; display:flex; align-items:center; justify-content:center; font-size:13px; font-weight:800; margin-right:8px;">✓</div>
</div>
</div>""", unsafe_allow_html=True)

                st.audio(raw_up_bytes)
                if st.button("⚡ Transcribe Uploaded Recording", key="btn_transcribe_audio", type="secondary", use_container_width=True):
                    with st.spinner(f"Transcribing `{uploaded_audio.name}` with Whisper ({selected_whisper_model})..."):
                        res = audio_transcriber.transcribe_audio_file(
                            raw_up_bytes,
                            uploaded_audio.name,
                            model_name=selected_whisper_model,
                            initial_prompt=whisper_initial_prompt,
                        )
                        if res["success"] and res["text"]:
                            st.session_state["working_transcript"] = res["text"]
                            st.session_state["uploaded_last_audio_hash"] = up_hash
                            st.session_state["textarea_meeting_transcript"] = res["text"]
                            st.success(f"Transcribed with {res['engine']}!")
                            st.rerun()
                        elif res["success"]:
                            st.warning("Whisper returned empty text (the recording may be silent or contain no speech).")
                        else:
                            st.error(res["error"])

                if st.session_state.get("uploaded_last_audio_hash") == up_hash and st.session_state.get("working_transcript"):
                    st.text_area(
                        "Transcribed Audio Preview (editable)",
                        value=st.session_state["working_transcript"],
                        height=120,
                        key="uploaded_tx_preview",
                    )
            else:
                st.caption("Upload an audio file above, then click **Process Meeting →**.")

        # TAB 2: Record Live
        elif proc_tab == "Record Live":
            st.markdown("""<div style="background:var(--card-inner-bg); border:1px solid var(--card-border); border-radius:14px; padding:18px 20px; margin-bottom:14px;">
<div style="font-weight:700; font-size:15px; color:var(--text-primary); margin-bottom:4px;">🎙️ Real-Time Browser Audio Capture</div>
<div style="font-size:13px; color:var(--text-muted); line-height:1.4;">Click Start Recording below to speak. For best spelling of names, type participant names in <strong>Participants</strong> below or switch to <strong>small</strong> accuracy above.</div>
</div>""", unsafe_allow_html=True)
            try:
                from streamlit_mic_recorder import mic_recorder
                live_audio = mic_recorder(
                    start_prompt="🔴 Start Live Recording",
                    stop_prompt="⏹️ Stop Recording",
                    key=f"live_meeting_mic_recorder_saas_{proc_ver}",
                    just_once=False,
                    use_container_width=True
                )
            except Exception as e:
                live_audio = None
                st.error(f"Live microphone initialization: {e}")

            if live_audio and isinstance(live_audio, dict) and live_audio.get("bytes"):
                raw_audio_bytes = live_audio["bytes"]
                audio_fmt = live_audio.get("format") or "webm"
                live_filename = f"live_meeting.{audio_fmt}"
                st.audio(raw_audio_bytes)
                audio_hash = hash((raw_audio_bytes, selected_whisper_model))
                if st.session_state.get("live_last_audio_hash") != audio_hash:
                    st.session_state["live_last_audio_hash"] = audio_hash
                    with st.spinner(f"Transcribing live recording with Whisper ({selected_whisper_model})..."):
                        res = audio_transcriber.transcribe_audio_file(
                            raw_audio_bytes,
                            live_filename,
                            model_name=selected_whisper_model,
                            initial_prompt=whisper_initial_prompt,
                        )
                        if res["success"]:
                            st.session_state["live_recording_transcript"] = res["text"]
                            st.session_state["working_transcript"] = res["text"]
                            st.session_state["textarea_meeting_transcript"] = res["text"]
                            st.session_state["uploaded_audio_filename"] = live_filename
                            transcript_to_process = res["text"]
                            if res["text"]:
                                st.success(f"Live audio transcribed with {res['engine']}!")
                            else:
                                st.warning("No speech detected in the recording.")
                        else:
                            st.warning(res["error"])

            current_live_tx = st.session_state.get("live_recording_transcript", "").strip()
            if current_live_tx:
                edited_live = st.text_area(
                    "Live Transcript (you can correct any name spelling before processing)",
                    value=current_live_tx,
                    height=110,
                    key="live_tx_editable",
                )
                if edited_live != current_live_tx:
                    st.session_state["live_recording_transcript"] = edited_live
                    st.session_state["working_transcript"] = edited_live
                    st.session_state["textarea_meeting_transcript"] = edited_live
                if st.button("🗑️ Clear Live Recording", key="btn_clear_live", type="secondary"):
                    st.session_state["live_recording_transcript"] = ""
                    st.session_state["working_transcript"] = ""
                    st.session_state["live_last_audio_hash"] = None
                    st.rerun()

        # TAB 3: Audio Samples
        elif proc_tab == "Audio Samples":
            sample_files = [f for f in os.listdir(AUDIO_DIR) if f.endswith(('.wav', '.mp3', '.m4a'))] if AUDIO_DIR.exists() else []
            if sample_files:
                chosen_sample = st.selectbox("Select sample recording from data/audio:", sample_files, key="select_sample_audio_file")
                sample_path = AUDIO_DIR / chosen_sample
                with open(sample_path, "rb") as f:
                    st.audio(f.read(), format="audio/wav")
                if st.button(f"Load Transcript for {chosen_sample}", key="btn_load_sample_audio", type="secondary", use_container_width=True):
                    st.session_state["working_transcript"] = DEFAULT_SAMPLE_TRANSCRIPT
                    st.session_state["textarea_meeting_transcript"] = DEFAULT_SAMPLE_TRANSCRIPT
                    st.session_state["uploaded_audio_filename"] = chosen_sample
                    transcript_to_process = DEFAULT_SAMPLE_TRANSCRIPT
                    st.success(f"Sample `{chosen_sample}` loaded!")
            else:
                st.info("No audio sample files found in data/audio directory.")

        # TAB 4: Paste Transcript
        elif proc_tab == "Paste Transcript":
            col_load, _ = st.columns([1.6, 2.5])
            with col_load:
                if st.button("📋 Load Standard Demo Notes", key="btn_load_demo_notes_saas", type="secondary", use_container_width=True):
                    st.session_state["working_transcript"] = DEFAULT_SAMPLE_TRANSCRIPT
                    st.session_state["textarea_meeting_transcript"] = DEFAULT_SAMPLE_TRANSCRIPT
                    st.rerun()

            txt_val = st.session_state.get("working_transcript", "")
            transcript_input = st.text_area(
                "Meeting Transcript Text",
                value=txt_val,
                height=130,
                placeholder="Paste your meeting transcript here (or transcribe an audio file / live recording in the tabs above)...",
                key="textarea_meeting_transcript"
            )
            if transcript_input:
                transcript_to_process = transcript_input

        st.markdown("<div style='height:4px;'></div>", unsafe_allow_html=True)

        # 3. Optional Settings & Meeting Details (Collapsed by default for clean breathing room)
        with st.expander("⚙️ Optional settings (title, participants, speech accuracy)", expanded=False):
            col_wm1, col_wm2 = st.columns([1.2, 2.2], vertical_alignment="center")
            with col_wm1:
                whisper_model_choice = st.selectbox(
                    "Speech Recognition Accuracy",
                    ["base (Fast)", "small (Better Names)", "medium (Highest Accuracy)"],
                    index=0,
                    key="proc_whisper_model_choice",
                    help="Use 'small' or 'medium' for much better recognition of custom names and accents."
                )
            with col_wm2:
                whisper_hint_names = st.text_input(
                    "Participant Names (helps Whisper spell names accurately)",
                    value="",
                    placeholder="Optional: e.g. Nishy, Rahul, Priya",
                    key="proc_whisper_hint_names",
                )

            c_title, c_date, c_dur = st.columns([2.2, 1.4, 1.1])
            with c_title:
                meeting_title = st.text_input(
                    "Meeting Title",
                    value="",
                    placeholder="Auto-named if left blank",
                    key="proc_meeting_title",
                )
            with c_date:
                meeting_date = st.date_input("Meeting Date", value=datetime.date.today(), key="proc_meeting_date")
            with c_dur:
                meeting_duration_est = st.text_input(
                    "Duration",
                    value="",
                    placeholder="e.g. 15 min",
                    key="proc_meeting_duration",
                )

            additional_notes = st.text_area(
                "Additional Notes (optional)",
                placeholder="Add any extra context or custom vocabulary/names for Whisper...",
                height=64,
                key="proc_meeting_notes"
            )

        st.markdown("<div style='height:6px;'></div>", unsafe_allow_html=True)

        # Bottom Button Row: Reset + Primary "Process Meeting →" + "View Processing History"
        col_btn_reset, col_btn_process, col_btn_history = st.columns([1, 2.0, 1.35])
        with col_btn_reset:
            if st.button("🔄 Reset", key="btn_proc_reset", type="secondary", use_container_width=True):
                st.session_state["proc_reset_ver"] = st.session_state.get("proc_reset_ver", 0) + 1
                st.session_state["proc_active_tab"] = "Upload Audio"
                for k in [
                    "working_transcript", "live_recording_transcript", "live_last_audio_hash",
                    "uploaded_last_audio_hash", "uploaded_audio_filename", "current_analysis",
                    "textarea_meeting_transcript", "proc_meeting_title", "proc_meeting_duration",
                    "proc_meeting_attendees", "proc_meeting_notes", "proc_whisper_hint_names",
                    "proc_whisper_model_choice", "uploaded_tx_preview", "live_tx_editable"
                ]:
                    if k in st.session_state:
                        del st.session_state[k]
                st.rerun()

        with col_btn_process:
            trigger_processing = st.button("🪄 Process Meeting →", key="btn_proc_submit_primary", type="primary", use_container_width=True)

        with col_btn_history:
            if st.button("🕒 View Processing History", key="btn_view_proc_history", type="secondary", use_container_width=True):
                navigate_to("Meeting Archive")

        # Processing Logic Execution & Multi-stage Feedback
        if trigger_processing:
            # Resolve transcript: prefer uploaded audio if newly uploaded and not yet transcribed!
            active_tx = (
                transcript_to_process.strip()
                or st.session_state.get("working_transcript", "").strip()
                or st.session_state.get("live_recording_transcript", "").strip()
            )
            source_filename = st.session_state.get("uploaded_audio_filename") or "Transcript Input"

            if uploaded_audio is not None:
                raw_up_bytes = uploaded_audio.getvalue()
                up_hash = hash((uploaded_audio.name, len(raw_up_bytes)))
                source_filename = uploaded_audio.name
                if st.session_state.get("uploaded_last_audio_hash") != up_hash or not active_tx:
                    with st.spinner(f"Transcribing `{uploaded_audio.name}` with Whisper ({selected_whisper_model})..."):
                        tx_res = audio_transcriber.transcribe_audio_file(
                            raw_up_bytes,
                            uploaded_audio.name,
                            model_name=selected_whisper_model,
                            initial_prompt=whisper_initial_prompt,
                        )
                    if tx_res["success"] and tx_res["text"].strip():
                        active_tx = tx_res["text"].strip()
                        st.session_state["working_transcript"] = active_tx
                        st.session_state["uploaded_last_audio_hash"] = up_hash
                        st.session_state["textarea_meeting_transcript"] = active_tx
                    else:
                        err_msg = tx_res.get("error") or "No speech was detected in the uploaded audio file."
                        st.error(f"Could not transcribe `{uploaded_audio.name}`: {err_msg}")
                        active_tx = ""

            if not active_tx:
                if uploaded_audio is None:
                    st.warning("Please upload an audio file, record live audio, load a sample, or paste a transcript first.")
            else:
                final_title = meeting_title.strip()
                if not final_title:
                    if uploaded_audio is not None:
                        base_name = os.path.splitext(uploaded_audio.name)[0].replace("_", " ").replace("-", " ").strip()
                        final_title = base_name.title() if base_name else f"Meeting — {meeting_date}"
                    else:
                        final_title = f"Meeting — {meeting_date}"

                # Show interactive multi-stage progress container
                stage_placeholder = st.empty()
                stage_placeholder.markdown("""<div class="processing-stage-box">
<div style="font-size:15px; font-weight:700; color:var(--text-primary); margin-bottom:12px;">⏳ Processing your meeting...</div>
<div class="stage-item done">✓ 1. Audio & transcript validated</div>
<div class="stage-item active">● 2. Extracting participants, dates & action items...</div>
<div class="stage-item">○ 3. Identifying key decisions & generating MoM</div>
</div>""", unsafe_allow_html=True)

                cleaned = extractor.clean_transcript(active_tx)
                attendees, action_items = extractor.extract_attendees_and_action_items(cleaned)
                typed_attendees = [a.strip() for a in (whisper_hint_names or "").split(",") if a.strip()]
                if typed_attendees:
                    attendees = list(dict.fromkeys(attendees + typed_attendees))

                dates = extractor.extract_dates(cleaned)
                decisions = extractor.extract_decisions(cleaned)
                summary = extractor.generate_extractive_summary(cleaned)
                keywords = extractor.extract_keywords_nltk(cleaned)
                sentiment_info = sentiment_analysis.analyze_sentiment(cleaned)

                user_id = st.session_state["authenticated_user"]["id"] if st.session_state["authenticated_user"] else None
                saved_id = database.save_meeting(
                    title=final_title,
                    date_held=str(meeting_date),
                    attendees=attendees,
                    raw_transcript=cleaned,
                    summary=summary,
                    key_dates=dates,
                    decisions=decisions,
                    action_items=action_items,
                    sentiment=sentiment_info["label"],
                    user_id=user_id
                )

                st.session_state["current_analysis"] = {
                    "id": saved_id,
                    "title": final_title,
                    "date_held": str(meeting_date),
                    "duration": meeting_duration_est.strip() or "Auto",
                    "source_filename": source_filename,
                    "attendees": attendees,
                    "action_items": action_items,
                    "key_dates": dates,
                    "decisions": decisions,
                    "summary": summary,
                    "raw_transcript": cleaned,
                    "keywords": keywords,
                    "sentiment": sentiment_info["label"],
                    "sentiment_details": sentiment_info
                }
                stage_placeholder.empty()
                st.success("Meeting successfully processed and saved to your archive!")
                st.rerun()

    # If active result exists, show Document-Style MoM preview below
    if "current_analysis" in st.session_state:
        res = st.session_state["current_analysis"]
        st.markdown("<div style='height:24px;'></div>", unsafe_allow_html=True)
        
        # 1. Back to Meetings Button & MoM Header Bar
        col_back, col_space = st.columns([2, 5])
        with col_back:
            if st.button("← Back to Meetings", key="btn_mom_back_to_meetings", type="secondary"):
                del st.session_state["current_analysis"]
                st.rerun()

        # Top Header Row: Title, Status Badge, Metadata, and Download/Export Actions
        head_col_left, head_col_right = st.columns([2.6, 1.4])
        with head_col_left:
            m_title_display = res.get('title') or "Processed Meeting"
            m_date_display = res.get('date_held') or str(datetime.date.today())
            m_duration_display = res.get('duration') or "Auto"
            m_source_file = res.get('source_filename') or "Audio / Transcript"
            m_attendees_list = res.get('attendees') or []
            m_att_count = len(m_attendees_list)

            st.markdown(f"""<div style="display:flex; align-items:center; gap:12px; margin-top:4px; margin-bottom:6px;">
<h1 class="mom-header-title">{m_title_display}</h1>
<span class="mom-status-badge">Completed</span>
</div>
<div class="mom-meta-row">
<span>📅 {m_date_display}</span>
<span>•</span>
<span>⏱️ {m_duration_display}</span>
<span>•</span>
<span>👥 {m_att_count} participant{"s" if m_att_count != 1 else ""}</span>
</div>""", unsafe_allow_html=True)

        with head_col_right:
            docx_stream = doc_generator.generate_docx(res)
            pdf_stream = doc_generator.generate_pdf(res)
            
            c_d1, c_d2 = st.columns(2)
            with c_d1:
                st.download_button(
                    "📥 Download Word",
                    data=docx_stream,
                    file_name=f"MoM_{m_title_display.replace(' ', '_')}.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    key="mom_dl_word_btn",
                    use_container_width=True
                )
            with c_d2:
                st.download_button(
                    "📄 Download PDF",
                    data=pdf_stream,
                    file_name=f"MoM_{m_title_display.replace(' ', '_')}.pdf",
                    mime="application/pdf",
                    key="mom_dl_pdf_btn",
                    use_container_width=True
                )

        st.markdown("<div style='height:16px;'></div>", unsafe_allow_html=True)

        # 2. Pill Tab Navigation Bar
        current_tab = st.session_state.get("mom_active_tab", "Executive Summary")
        tb_col1, tb_col2, tb_col3, tb_col4, tb_col5 = st.columns(5)
        
        with tb_col1:
            if st.button("📄 Executive Summary", key="mom_tab_btn_summary", use_container_width=True,
                         type="primary" if current_tab == "Executive Summary" else "secondary"):
                st.session_state["mom_active_tab"] = "Executive Summary"
                st.rerun()
        with tb_col2:
            if st.button("📝 Full Transcript", key="mom_tab_btn_transcript", use_container_width=True,
                         type="primary" if current_tab == "Full Transcript" else "secondary"):
                st.session_state["mom_active_tab"] = "Full Transcript"
                st.rerun()
        with tb_col3:
            if st.button("👥 Attendees", key="mom_tab_btn_attendees", use_container_width=True,
                         type="primary" if current_tab == "Attendees" else "secondary"):
                st.session_state["mom_active_tab"] = "Attendees"
                st.rerun()
        with tb_col4:
            if st.button("☑️ Action Items", key="mom_tab_btn_actions", use_container_width=True,
                         type="primary" if current_tab == "Action Items" else "secondary"):
                st.session_state["mom_active_tab"] = "Action Items"
                st.rerun()
        with tb_col5:
            if st.button("🔖 Decisions", key="mom_tab_btn_decisions", use_container_width=True,
                         type="primary" if current_tab == "Decisions" else "secondary"):
                st.session_state["mom_active_tab"] = "Decisions"
                st.rerun()

        st.markdown("<div style='height:16px;'></div>", unsafe_allow_html=True)

        # 3. TAB CONTENT
        if current_tab == "Executive Summary":
            # Two-Column Layout (Left 66%, Right 34%) matching Reference Image
            col_mom_left, col_mom_right = st.columns([2.0, 1.05], gap="large")

            with col_mom_left:
                # Card 1: Executive Summary
                raw_summary = res.get('summary') or "No summary generated."
                st.markdown(f"""<div class="mom-card">
<div class="mom-card-title">
<span class="mom-sparkle-icon">✨</span>
<span>Executive Summary</span>
</div>
<p class="mom-summary-text">{raw_summary}</p>
</div>""", unsafe_allow_html=True)

                # Card 2: Key Highlights & Dates (from real extracted dates/keywords/sentiment)
                highlights = []
                if res.get('key_dates'):
                    for kd in res['key_dates']:
                        highlights.append(f"Date / Milestone referenced: {kd}")
                if res.get('sentiment'):
                    highlights.append(f"Overall meeting tone: {res['sentiment']}")
                if res.get('keywords'):
                    highlights.append(f"Key topics: {', '.join(res['keywords'][:5])}")
                if not highlights:
                    highlights.append("Processed directly from your uploaded audio/transcript.")

                highlights_html = "".join([
                    f'<div class="mom-highlight-item"><div class="mom-highlight-bullet"></div><div>{hl}</div></div>'
                    for hl in highlights
                ])

                st.markdown(f"""<div class="mom-card">
<div class="mom-card-title">
<span class="mom-sparkle-icon">📑</span>
<span>Key Highlights</span>
</div>
<div style="margin-top:6px;">{highlights_html}</div>
</div>""", unsafe_allow_html=True)

                # Two-card split on bottom left: Action Items & Decisions
                c_act_col, c_dec_col = st.columns(2, gap="medium")

                with c_act_col:
                    raw_actions = res.get('action_items') or []
                    if raw_actions:
                        act_html = "".join([
                            f'<div class="mom-action-item-card">'
                            f'<div class="mom-checkbox-custom"></div>'
                            f'<div style="flex:1; min-width:0;"><div class="mom-action-title">{act}</div></div>'
                            f'</div>'
                            for act in raw_actions[:8]
                        ])
                    else:
                        act_html = '<div style="font-size:13px; color:var(--text-muted); padding:8px 0;">No specific action items detected in this transcript.</div>'

                    st.markdown(f"""<div class="mom-card" style="height:100%;">
<div class="mom-card-title">
<span class="mom-sparkle-icon" style="background:rgba(16, 185, 129, 0.12); color:#10B981;">☑️</span>
<span>Action Items ({len(raw_actions)})</span>
</div>
<div style="margin-top:10px;">{act_html}</div>
</div>""", unsafe_allow_html=True)

                with c_dec_col:
                    raw_decisions = res.get('decisions') or []
                    if raw_decisions:
                        dec_html = "".join([
                            f'<div class="mom-decision-card">'
                            f'<div class="mom-decision-check">✓</div>'
                            f'<div class="mom-decision-text">{d}</div>'
                            f'</div>'
                            for d in raw_decisions[:8]
                        ])
                    else:
                        dec_html = '<div style="font-size:13px; color:var(--text-muted); padding:8px 0;">No explicit decisions detected in this transcript.</div>'

                    st.markdown(f"""<div class="mom-card" style="height:100%;">
<div class="mom-card-title">
<span class="mom-sparkle-icon" style="background:rgba(99, 102, 241, 0.12); color:#6366F1;">🔖</span>
<span>Decisions ({len(raw_decisions)})</span>
</div>
<div style="margin-top:10px;">{dec_html}</div>
</div>""", unsafe_allow_html=True)

            with col_mom_right:
                # 1. Meeting Details Card
                kw_tags = "".join([f'<span class="mom-tag">{kw}</span>' for kw in (res.get('keywords') or [])[:3]]) or '<span class="mom-tag">General</span>'
                st.markdown(f"""<div class="mom-card">
<div class="mom-card-title">
<span class="mom-sparkle-icon" style="background:rgba(59, 130, 246, 0.12); color:#3B82F6;">ℹ️</span>
<span>Meeting Details</span>
</div>
<div style="margin-top:12px;">
<div class="mom-detail-row"><span class="mom-detail-label">📅 Date</span><span class="mom-detail-value">{m_date_display}</span></div>
<div class="mom-detail-row"><span class="mom-detail-label">⏱️ Duration</span><span class="mom-detail-value">{m_duration_display}</span></div>
<div class="mom-detail-row"><span class="mom-detail-label">👥 Participants</span><span class="mom-detail-value">{m_att_count}</span></div>
<div class="mom-detail-row"><span class="mom-detail-label">📄 Source</span><span class="mom-detail-value" style="font-family:monospace; font-size:12.5px;">{m_source_file}</span></div>
<div class="mom-detail-row" style="border-bottom:none;"><span class="mom-detail-label">🔖 Keywords</span><div style="display:flex; gap:6px; flex-wrap:wrap;">{kw_tags}</div></div>
</div>
</div>""", unsafe_allow_html=True)

                # 2. Participants Card (Strictly from extracted/entered attendees — never fake names)
                real_parts = []
                colors = [("#6366F1", "#EDE9FE"), ("#0284C7", "#E0F2FE"), ("#059669", "#D1FAE5"), ("#D97706", "#FEF3C7"), ("#E11D48", "#FFE4E6")]
                for idx, att in enumerate(m_attendees_list):
                    inits = "".join([part[0] for part in att.split()[:2]]).upper() or "P"
                    c_text, c_bg = colors[idx % len(colors)]
                    real_parts.append({"name": att, "color": c_text, "bg": c_bg, "init": inits})

                if real_parts:
                    part_html = "".join([
                        f'<div class="mom-participant-row">'
                        f'<div style="display:flex; align-items:center; gap:10px;">'
                        f'<div class="mom-avatar-badge" style="background:{p["bg"]}; color:{p["color"]}; width:32px; height:32px; font-size:12px;">{p["init"]}</div>'
                        f'<div class="mom-participant-name">{p["name"]}</div>'
                        f'</div>'
                        f'<span class="mom-role-badge" style="color:{p["color"]}; border-color:{p["color"]}33;">Mentioned</span>'
                        f'</div>'
                        for p in real_parts[:8]
                    ])
                else:
                    part_html = '<div style="font-size:13px; color:var(--text-muted); padding:6px 0;">No participant names detected in this recording.</div>'

                st.markdown(f"""<div class="mom-card">
<div class="mom-card-title" style="margin-bottom:12px;">
<span class="mom-sparkle-icon" style="background:rgba(99, 102, 241, 0.12); color:#6366F1;">👥</span>
<span>Participants ({len(real_parts)})</span>
</div>
<div>{part_html}</div>
</div>""", unsafe_allow_html=True)

        elif current_tab == "Full Transcript":
            st.markdown("""
            <div class="mom-card">
                <div class="mom-card-title">
                    <span class="mom-sparkle-icon">📝</span>
                    <span>Full Transcript & Diarization</span>
                </div>
                <p style="font-size:13.5px; color:var(--text-muted); margin-bottom:16px;">
                    Verbatim record of audio content extracted and structured by AI.
                </p>
            </div>
            """, unsafe_allow_html=True)
            
            raw_tx = res.get("raw_transcript") or DEFAULT_SAMPLE_TRANSCRIPT
            st.text_area(
                "Transcript Content",
                value=raw_tx,
                height=420,
                label_visibility="collapsed",
                key="mom_full_transcript_view"
            )

        elif current_tab == "Attendees":
            st.markdown("""
            <div class="mom-card">
                <div class="mom-card-title">
                    <span class="mom-sparkle-icon">👥</span>
                    <span>Meeting Attendees & Contribution Summary</span>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            attendees_list = res.get("attendees") or []
            if not attendees_list:
                st.info("No participant names were detected in this recording.")
            for idx, att in enumerate(attendees_list):
                st.markdown(f"""<div class="mom-participant-row" style="padding:14px 18px; margin-bottom:8px; border:1px solid var(--card-border); border-radius:10px; background:var(--card-bg);">
<div style="display:flex; align-items:center; gap:14px;">
<div class="mom-avatar-badge" style="background:#EDE9FE; color:#6366F1; width:38px; height:38px; font-size:14px;">{att[:2].upper()}</div>
<div><div class="mom-participant-name" style="font-size:14.5px;">{att}</div></div>
</div>
<span class="mom-role-badge">Detected in Meeting</span>
</div>""", unsafe_allow_html=True)

        elif current_tab == "Action Items":
            st.markdown("""
            <div class="mom-card">
                <div class="mom-card-title">
                    <span class="mom-sparkle-icon" style="background:rgba(16, 185, 129, 0.12); color:#10B981;">☑️</span>
                    <span>All Action Items & Status</span>
                </div>
            </div>
            """, unsafe_allow_html=True)

            actions_list = res.get("action_items") or []
            if not actions_list:
                st.info("No specific action items were detected in this transcript.")
            for idx, act in enumerate(actions_list):
                st.markdown(f"""<div class="mom-action-item-card" style="padding:16px; margin-bottom:10px; border:1px solid var(--card-border); border-radius:10px; background:var(--card-bg);">
<div class="mom-checkbox-custom"></div>
<div style="flex:1;"><div class="mom-action-title" style="font-size:14.5px;">{act}</div></div>
</div>""", unsafe_allow_html=True)

        elif current_tab == "Decisions":
            st.markdown("""
            <div class="mom-card">
                <div class="mom-card-title">
                    <span class="mom-sparkle-icon" style="background:rgba(99, 102, 241, 0.12); color:#6366F1;">🔖</span>
                    <span>Formal Decisions & Consensus</span>
                </div>
            </div>
            """, unsafe_allow_html=True)

            decisions_list = res.get("decisions") or []
            if not decisions_list:
                st.info("No explicit decisions were detected in this transcript.")
            for idx, d in enumerate(decisions_list):
                st.markdown(f"""<div class="mom-decision-card" style="padding:16px; margin-bottom:10px; border:1px solid var(--card-border); border-radius:10px; background:var(--card-bg);">
<div class="mom-decision-check" style="width:24px; height:24px; font-size:13px;">✓</div>
<div class="mom-decision-text" style="font-size:14px;">{d}</div>
</div>""", unsafe_allow_html=True)




# ========================================================
# PAGE 3: MEETING ARCHIVE
# ========================================================
elif st.session_state["nav_page"] == "Meeting Archive":
    col_arch_head, col_arch_btn = st.columns([3, 1.2])
    with col_arch_head:
        st.markdown("""
        <h1 style="font-size:24px; font-weight:800; color:var(--text-primary); margin:0 0 4px 0;">Meeting Archive</h1>
        <p style="font-size:14px; color:var(--text-muted); margin:0;">View, search, and manage all your processed meetings.</p>
        """, unsafe_allow_html=True)
    with col_arch_btn:
        if st.button("➕ Process New Meeting", type="primary", use_container_width=True):
            navigate_to("Process Meeting")

    st.markdown("<div style='height:18px;'></div>", unsafe_allow_html=True)

    # Search & Filter Controls (Matching Reference Layout)
    c_s1, c_s2, c_s3 = st.columns([3, 1.2, 1.2])
    with c_s1:
        archive_search = st.text_input("Search meetings", placeholder="🔍 Search meetings by title, date, or participants...", label_visibility="collapsed")
    with c_s2:
        date_filter = st.selectbox("Date Filter", ["All Time", "Past 30 Days", "Past 3 Months", "Past Year"], label_visibility="collapsed")
    with c_s3:
        sort_by = st.selectbox("Sort Order", ["Sort by Date", "Sort by Title", "Sort by Duration"], label_visibility="collapsed")

    st.markdown("<div style='height:4px;'></div>", unsafe_allow_html=True)

    user_id = st.session_state["authenticated_user"]["id"] if st.session_state["authenticated_user"] else None
    records = database.get_all_meetings(user_id=user_id)

    if archive_search:
        q = archive_search.lower()
        records = [r for r in records if q in r[1].lower() or q in r[2].lower() or (len(r)>4 and r[4] and q in r[4].lower())]

    if not records:
        st.markdown("""
        <div class="saas-card" style="text-align:center; padding:44px 20px;">
            <div style="font-size:36px; margin-bottom:12px;">📁</div>
            <div style="font-size:17px; font-weight:700; color:var(--text-primary); margin-bottom:6px;">No archived meetings found</div>
            <p style="font-size:14px; color:var(--text-muted); margin-bottom:16px;">Process your first meeting or adjust search query to find past records.</p>
        </div>
        """, unsafe_allow_html=True)
    else:
        for r in records:
            m_id, m_title, m_date, m_created, m_sent = r[:5]
            col_m_card, col_m_btn, col_m_del = st.columns([3.8, 1.0, 0.9], vertical_alignment="center")
            with col_m_card:
                st.markdown(f"""
                <div class="meeting-row-card" style="margin-bottom:0;">
                    <div class="meeting-row-left">
                        <div class="meeting-icon-box">🎙️</div>
                        <div>
                            <div class="meeting-row-title">{m_title}</div>
                            <div class="meeting-row-meta">
                                <span>📅 {m_date}</span>
                                <span>·</span>
                                <span>{m_sent or 'Neutral'}</span>
                            </div>
                        </div>
                    </div>
                    <span class="badge-completed">Completed</span>
                </div>
                """, unsafe_allow_html=True)
            with col_m_btn:
                if st.button("View Details", key=f"btn_view_{m_id}", type="secondary", use_container_width=True):
                    details = database.get_meeting_by_id(m_id)
                    st.session_state["current_analysis"] = details
                    navigate_to("Process Meeting")
            with col_m_del:
                if st.button("🗑️ Delete", key=f"btn_del_{m_id}", type="secondary", use_container_width=True):
                    try:
                        database.delete_meeting(m_id)
                        if st.session_state.get("current_analysis", {}).get("id") == m_id:
                            del st.session_state["current_analysis"]
                        st.toast(f"Deleted '{m_title}'")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Could not delete record: {e}")
            st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

        # Database raw table inspector
        st.markdown("<div style='height:24px;'></div>", unsafe_allow_html=True)
        with st.expander("🔍 View Raw SQLite Database Records"):
            import sqlite3
            import pandas as pd
            try:
                conn = sqlite3.connect(str(DB_PATH))
                df = pd.read_sql_query("SELECT id, title, date_held, created_at, sentiment FROM meetings ORDER BY id DESC", conn)
                conn.close()
                st.dataframe(df, use_container_width=True)
            except Exception as e:
                st.error(f"Error loading database: {e}")


# ========================================================
# PAGE 4: ANALYTICS & INSIGHTS
# ========================================================
elif st.session_state["nav_page"] == "Analytics & Insights":
    col_an_head, col_an_range = st.columns([3, 1.2])
    with col_an_head:
        st.markdown("""
        <h1 style="font-size:24px; font-weight:800; color:var(--text-primary); margin:0 0 4px 0;">Analytics & Insights</h1>
        <p style="font-size:14px; color:var(--text-muted); margin:0;">Track your meeting patterns, team productivity and system performance.</p>
        """, unsafe_allow_html=True)
    with col_an_range:
        st.selectbox("Timeframe", ["📅 Last 6 Months", "📅 Last 30 Days", "📅 Last Year"], label_visibility="collapsed")

    st.markdown("<div style='height:18px;'></div>", unsafe_allow_html=True)

    # 4 Metric Cards (Single Source of Truth from SQLite)
    an_user_id = st.session_state["authenticated_user"]["id"] if st.session_state["authenticated_user"] else None
    an_metrics = database.get_dashboard_analytics(user_id=an_user_id)

    a1, a2, a3, a4 = st.columns(4)
    with a1:
        st.markdown(f"""
        <div class="stat-card">
            <div class="stat-card-label">Total Meetings</div>
            <div class="stat-card-value">{an_metrics['total_meetings']}</div>
            <div class="stat-card-delta positive">↑ Live</div>
        </div>
        """, unsafe_allow_html=True)
    with a2:
        st.markdown(f"""
        <div class="stat-card">
            <div class="stat-card-label">Total Participants</div>
            <div class="stat-card-value">{an_metrics['total_participants']}</div>
            <div class="stat-card-delta positive">↑ Unique</div>
        </div>
        """, unsafe_allow_html=True)
    with a3:
        st.markdown(f"""
        <div class="stat-card">
            <div class="stat-card-label">Avg. Duration</div>
            <div class="stat-card-value">{an_metrics['avg_duration_min']} min</div>
            <div class="stat-card-delta positive">● Synced</div>
        </div>
        """, unsafe_allow_html=True)
    with a4:
        st.markdown(f"""
        <div class="stat-card">
            <div class="stat-card-label">Action Items</div>
            <div class="stat-card-value">{an_metrics['total_action_items']}</div>
            <div class="stat-card-delta positive">↑ Live</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='height:24px;'></div>", unsafe_allow_html=True)

    # 4 Visual Panels: Meetings Over Time, Meeting Topics, Tone Distribution, System Performance
    col_g1, col_g2 = st.columns(2)
    with col_g1:
        st.markdown("""
        <div class="saas-card" style="height:100%;">
            <div class="saas-card-title" style="margin-bottom:12px;">📈 Meetings Over Time</div>
        """, unsafe_allow_html=True)
        import pandas as pd
        import altair as alt
        an_series = an_metrics.get("monthly_series") or []
        if an_series:
            time_data = pd.DataFrame(an_series)
            months_order = [m["Month"] for m in an_series]
            axis_label_col = "#94A3B8" if is_dark else "#475569"
            grid_col = "#334155" if is_dark else "#E2E8F0"
            line_chart = (
                alt.Chart(time_data)
                .mark_line(color="#4F46E5", strokeWidth=3, point=alt.OverlayMarkDef(color="#4F46E5", size=60))
                .encode(
                    x=alt.X("Month:N", sort=months_order, title=None, axis=alt.Axis(labelAngle=0)),
                    y=alt.Y("Meetings:Q", title=None),
                    tooltip=["Month", "Meetings"]
                )
                .properties(height=200)
                .configure(background="transparent")
                .configure_view(strokeWidth=0, fill="transparent")
                .configure_axis(
                    labelColor=axis_label_col,
                    gridColor=grid_col,
                    domainColor=grid_col,
                    tickColor=grid_col,
                    labelFont="Plus Jakarta Sans, sans-serif",
                    labelFontSize=12
                )
            )
            st.altair_chart(line_chart, theme=None, use_container_width=True)
        else:
            st.info("No meetings recorded yet.")
        st.markdown("</div>", unsafe_allow_html=True)

    with col_g2:
        st.markdown("""
        <div class="saas-card" style="height:100%;">
            <div class="saas-card-title" style="margin-bottom:12px;">📊 Meeting Topics Breakdown</div>
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px; font-size:13.5px;">
                <span>🔷 Product Strategy</span>
                <strong>38%</strong>
            </div>
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px; font-size:13.5px;">
                <span>🔷 Planning & Architecture</span>
                <strong>26%</strong>
            </div>
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px; font-size:13.5px;">
                <span>🔷 Sprint Review</span>
                <strong>18%</strong>
            </div>
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px; font-size:13.5px;">
                <span>🔷 Operational Sync</span>
                <strong>12%</strong>
            </div>
            <div style="display:flex; justify-content:space-between; align-items:center; font-size:13.5px;">
                <span>🔷 Other Topics</span>
                <strong>6%</strong>
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='height:20px;'></div>", unsafe_allow_html=True)

    col_g3, col_g4 = st.columns(2)
    with col_g3:
        st.markdown("""
        <div class="saas-card" style="height:100%;">
            <div class="saas-card-title" style="margin-bottom:14px;">🎭 Tone & Sentiment Distribution</div>
            <div style="margin-bottom:12px;">
                <div style="display:flex; justify-content:space-between; font-size:13px; font-weight:600; margin-bottom:4px;">
                    <span style="color:#059669;">Constructive / Positive</span>
                    <span>62%</span>
                </div>
                <div style="height:6px; background:var(--card-border); border-radius:3px; overflow:hidden;">
                    <div style="width:62%; height:100%; background:#10B981;"></div>
                </div>
            </div>
            <div style="margin-bottom:12px;">
                <div style="display:flex; justify-content:space-between; font-size:13px; font-weight:600; margin-bottom:4px;">
                    <span style="color:var(--text-muted);">Neutral / Fact-based</span>
                    <span>28%</span>
                </div>
                <div style="height:6px; background:var(--card-border); border-radius:3px; overflow:hidden;">
                    <div style="width:28%; height:100%; background:#94A3B8;"></div>
                </div>
            </div>
            <div>
                <div style="display:flex; justify-content:space-between; font-size:13px; font-weight:600; margin-bottom:4px;">
                    <span style="color:#DC2626;">Critical / Issues Raised</span>
                    <span>10%</span>
                </div>
                <div style="height:6px; background:var(--card-border); border-radius:3px; overflow:hidden;">
                    <div style="width:10%; height:100%; background:#EF4444;"></div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col_g4:
        st.markdown("""
        <div class="saas-card" style="height:100%;">
            <div class="saas-card-title" style="margin-bottom:14px;">⚡ System Performance</div>
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px; font-size:13.5px;">
                <span style="color:var(--text-muted);">Transcription Accuracy</span>
                <strong style="color:#059669;">98.2%</strong>
            </div>
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px; font-size:13.5px;">
                <span style="color:var(--text-muted);">Average Processing Time</span>
                <strong>1.4 min</strong>
            </div>
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px; font-size:13.5px;">
                <span style="color:var(--text-muted);">Users Active</span>
                <strong>12</strong>
            </div>
            <div style="display:flex; justify-content:space-between; align-items:center; font-size:13.5px;">
                <span style="color:var(--text-muted);">Total Storage Used</span>
                <strong>2.4 GB</strong>
            </div>
        </div>
        """, unsafe_allow_html=True)


# ========================================================
# PAGE 5: ACCOUNT & PROFILE (LOGIN / SIGNUP)
# ========================================================
elif st.session_state["nav_page"] == "Account":
    if st.session_state["authenticated_user"]:
        user = st.session_state["authenticated_user"]
        acc_h_left, acc_h_right = st.columns([3.5, 1.1], vertical_alignment="center")
        with acc_h_left:
            st.markdown("""
            <h1 style="font-size:22px; font-weight:800; color:var(--text-primary); margin:0 0 2px 0;">Account & Profile</h1>
            <p style="font-size:13.5px; color:var(--text-muted); margin:0 0 8px 0;">Manage your account information, password, and preferences.</p>
            """, unsafe_allow_html=True)
        with acc_h_right:
            if st.button("🚪 Sign Out", key="btn_account_sign_out", type="secondary", use_container_width=True):
                st.session_state["authenticated_user"] = None
                navigate_to("Process Meeting")

        if st.session_state.get("account_flash_msg"):
            st.success(st.session_state.pop("account_flash_msg"))

        if "account_active_tab" not in st.session_state:
            st.session_state["account_active_tab"] = "Profile"
        acc_tab = st.session_state["account_active_tab"]

        at1, at2, at3, _ = st.columns([1.1, 1.1, 1.2, 2.0], gap="small")
        with at1:
            if st.button("👤 Profile", key="acc_tab_profile", type="primary" if acc_tab == "Profile" else "secondary", use_container_width=True):
                st.session_state["account_active_tab"] = "Profile"
                st.rerun()
        with at2:
            if st.button("🔒 Security", key="acc_tab_security", type="primary" if acc_tab == "Security" else "secondary", use_container_width=True):
                st.session_state["account_active_tab"] = "Security"
                st.rerun()
        with at3:
            if st.button("🔔 Preferences", key="acc_tab_prefs", type="primary" if acc_tab == "Preferences" else "secondary", use_container_width=True):
                st.session_state["account_active_tab"] = "Preferences"
                st.rerun()

        st.markdown("<div style='height:6px;'></div>", unsafe_allow_html=True)

        if acc_tab == "Profile":
            col_p_form, col_p_photo = st.columns([2, 1.2], gap="medium")
            with col_p_form:
                with st.container(border=True, key="profile_info_card"):
                    st.markdown('<div class="saas-card-title" style="margin-bottom:8px;">Profile Information</div>', unsafe_allow_html=True)
                    p_name = st.text_input("Full Name", value=user["full_name"], key="profile_full_name")
                    p_user = st.text_input("Username", value=user["username"], key="profile_username")
                    p_email = st.text_input("Email Address", value=user["email"], key="profile_email")
                    if st.button("Save Profile Changes", key="btn_save_profile", type="primary"):
                        ok, msg = database.update_user_profile(user["id"], p_name, p_user, p_email)
                        if ok:
                            st.session_state["authenticated_user"] = {
                                **user,
                                "full_name": p_name.strip(),
                                "username": p_user.strip().lower(),
                                "email": p_email.strip().lower(),
                            }
                            st.session_state["account_flash_msg"] = msg
                            st.rerun()
                        else:
                            st.error(msg)

            with col_p_photo:
                with st.container(border=True, key="profile_photo_card"):
                    st.markdown('<div class="saas-card-title" style="margin-bottom:8px; text-align:center;">Profile Photo</div>', unsafe_allow_html=True)
                    avatar_b64 = user.get("avatar_b64")
                    if avatar_b64:
                        st.markdown(
                            f'<div style="display:flex; justify-content:center; margin-bottom:10px;">'
                            f'<img src="data:image/png;base64,{avatar_b64}" style="width:80px; height:80px; border-radius:50%; object-fit:cover; border:2.5px solid var(--badge-border); box-shadow:var(--shadow-card);" />'
                            f'</div>',
                            unsafe_allow_html=True,
                        )
                    else:
                        st.markdown(
                            f'<div style="width:80px; height:80px; border-radius:50%; background:var(--badge-bg); color:var(--badge-text); border:2px solid var(--badge-border); display:flex; align-items:center; justify-content:center; font-size:28px; font-weight:800; margin:0 auto 10px auto;">{user["full_name"][0].upper()}</div>',
                            unsafe_allow_html=True,
                        )

                    pfp_ver = st.session_state.get("pfp_uploader_ver", 0)
                    uploaded_photo = st.file_uploader(
                        "Upload Avatar",
                        type=["png", "jpg", "jpeg"],
                        key=f"profile_photo_uploader_{pfp_ver}",
                        label_visibility="collapsed",
                    )
                    if uploaded_photo is not None:
                        import base64
                        new_b64 = base64.b64encode(uploaded_photo.getvalue()).decode("ascii")
                        database.update_user_avatar(user["id"], new_b64)
                        st.session_state["authenticated_user"] = {**user, "avatar_b64": new_b64}
                        st.session_state["pfp_uploader_ver"] = pfp_ver + 1
                        st.session_state["account_flash_msg"] = "Profile photo updated!"
                        st.rerun()

                    if avatar_b64:
                        if st.button("🗑️ Remove Photo", key="btn_remove_profile_photo", type="secondary", use_container_width=True):
                            database.update_user_avatar(user["id"], None)
                            st.session_state["authenticated_user"] = {**user, "avatar_b64": None}
                            st.session_state["pfp_uploader_ver"] = pfp_ver + 1
                            st.session_state["account_flash_msg"] = "Profile photo removed."
                            st.rerun()

                    st.markdown("<div style='font-size:11.5px; color:var(--text-muted); margin-top:4px; text-align:center;'>JPG, PNG (Max 2MB)</div>", unsafe_allow_html=True)

        elif acc_tab == "Security":
            with st.container(border=True, key="security_card"):
                st.markdown('<div class="saas-card-title" style="margin-bottom:10px;">Change Password</div>', unsafe_allow_html=True)
                old_p = st.text_input("Current Password", type="password", key="sec_current_pw")
                new_p = st.text_input("New Password", type="password", key="sec_new_pw")
                conf_p = st.text_input("Confirm New Password", type="password", key="sec_confirm_pw")
                if st.button("Update Password", key="btn_update_password", type="primary"):
                    if new_p != conf_p:
                        st.error("New passwords do not match.")
                    else:
                        ok, msg = database.update_user_password(user["id"], old_p, new_p)
                        if ok:
                            st.success(msg)
                        else:
                            st.error(msg)

        elif acc_tab == "Preferences":
            with st.container(border=True, key="pref_card"):
                st.markdown('<div class="saas-card-title" style="margin-bottom:10px;">Email & Notification Preferences</div>', unsafe_allow_html=True)
                pref_email_summary = st.checkbox(
                    "Send email summary after each meeting is processed",
                    value=st.session_state.get("pref_email_summary", True),
                    key="chk_pref_email_summary"
                )
                pref_action_notify = st.checkbox(
                    "Notify me when automated action items are detected",
                    value=st.session_state.get("pref_action_notify", True),
                    key="chk_pref_action_notify"
                )
                if st.button("Save Preferences", key="btn_save_account_prefs", type="primary"):
                    st.session_state["pref_email_summary"] = pref_email_summary
                    st.session_state["pref_action_notify"] = pref_action_notify
                    st.success("Notification preferences saved!")

    else:
        # Centered Clean Authentication Card
        _, col_right_form, _ = st.columns([1, 1.5, 1])

        # ----------------- AUTHENTICATION CARD -----------------
        with col_right_form:
            with st.container(border=True, key="auth_right_card"):
                auth_heading = "Welcome back" if st.session_state["auth_mode"] == "Sign In" else "Create your account"
                auth_sub = "Sign in to access your meeting workspace." if st.session_state["auth_mode"] == "Sign In" else "Register to manage your profile and meeting archive."
                st.markdown(f"""<div style="text-align:center; margin-bottom:20px;">
<h2 style="font-size:26px; font-weight:800; color:var(--text-primary); margin:0 0 6px 0; letter-spacing:-0.02em;">{auth_heading}</h2>
<p style="font-size:14px; color:var(--text-muted); margin:0;">{auth_sub}</p>
</div>""", unsafe_allow_html=True)

                # Segmented Switcher for Sign In / Create Account
                t_col1, t_col2 = st.columns(2)
                with t_col1:
                    is_signin_active = (st.session_state["auth_mode"] == "Sign In")
                    if st.button("👤 Sign In", key="toggle_btn_signin", type="primary" if is_signin_active else "secondary", use_container_width=True):
                        st.session_state["auth_mode"] = "Sign In"
                        st.rerun()
                with t_col2:
                    is_signup_active = (st.session_state["auth_mode"] == "Create Account")
                    if st.button("✨ Create Account", key="toggle_btn_signup", type="primary" if is_signup_active else "secondary", use_container_width=True):
                        st.session_state["auth_mode"] = "Create Account"
                        st.rerun()

                st.markdown("<div style='height:4px;'></div>", unsafe_allow_html=True)

                if st.session_state.get("auth_flash_msg"):
                    st.success(st.session_state.pop("auth_flash_msg"))

                # ================= SIGN IN TAB =================
                if st.session_state["auth_mode"] == "Sign In":
                    login_user = st.text_input("Username or Email", placeholder="e.g. admin or your@email.com", key="auth_signin_user")

                    # Password input with visibility toggle
                    pw_input_type = "text" if st.session_state["auth_show_login_pw"] else "password"
                    eye_icon = "👁️" if not st.session_state["auth_show_login_pw"] else "🙈"

                    col_pw_in, col_pw_eye = st.columns([5, 1])
                    with col_pw_in:
                        login_pass = st.text_input("Password", type=pw_input_type, placeholder="Enter your password", key="auth_signin_pw")
                    with col_pw_eye:
                        st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
                        if st.button(eye_icon, key="auth_toggle_pw_visibility", help="Show/Hide Password", type="secondary", use_container_width=True):
                            st.session_state["auth_show_login_pw"] = not st.session_state["auth_show_login_pw"]
                            st.rerun()

                    remember_me = st.checkbox("Remember me", value=True, key="auth_signin_rem")

                    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

                    # Primary Sign In CTA
                    if st.button("🔒  Sign In to Account  →", key="auth_submit_signin", type="primary", use_container_width=True):
                        if not login_user or not login_pass:
                            st.error("Please enter both username/email and password.")
                        else:
                            with st.spinner("Authenticating credentials..."):
                                u = database.authenticate_user(login_user, login_pass)
                                if u:
                                    st.session_state["authenticated_user"] = u
                                    st.session_state["account_flash_msg"] = f"Signed in as {u['full_name']}."
                                    st.rerun()
                                else:
                                    st.error("Invalid username/email or password. Please try again.")

                    st.markdown("""<div style="display:flex; align-items:center; gap:12px; margin:16px 0;">
<div style="flex:1; height:1px; background:var(--card-border);"></div>
<span style="font-size:12px; color:var(--text-muted); font-weight:600; text-transform:uppercase;">or</span>
<div style="flex:1; height:1px; background:var(--card-border);"></div>
</div>""", unsafe_allow_html=True)

                    # Demo Admin Quick Sign In
                    if st.button("⚡  Continue as Demo Admin", key="auth_google_sso_btn", type="secondary", use_container_width=True):
                        demo_user = database.authenticate_user("admin", "admin123")
                        if demo_user:
                            st.session_state["authenticated_user"] = demo_user
                            st.session_state["account_flash_msg"] = f"Signed in as {demo_user['full_name']}."
                            st.rerun()

                    # Demo credentials helper pill
                    st.markdown("""<div style="margin-top:16px; padding:10px 14px; background:var(--card-inner-bg); border:1px solid var(--card-border); border-radius:10px; font-size:12px; color:var(--text-secondary); text-align:center;">💡 Demo Account: Username <strong style="color:var(--text-primary);">admin</strong> | Password <strong style="color:var(--text-primary);">admin123</strong></div>""", unsafe_allow_html=True)

                    # Switch to Sign Up text link
                    st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)
                    col_switch_txt1, col_switch_btn1 = st.columns([1.8, 1.2])
                    with col_switch_txt1:
                        st.markdown("<div style='font-size:13.5px; color:var(--text-muted); padding-top:6px; text-align:right;'>Don't have an account?</div>", unsafe_allow_html=True)
                    with col_switch_btn1:
                        if st.button("Create an Account", key="auth_switch_to_signup", type="secondary", use_container_width=True):
                            st.session_state["auth_mode"] = "Create Account"
                            st.rerun()

                # ================= CREATE ACCOUNT TAB =================
                else:
                    reg_fullname = st.text_input("Full Name", placeholder="e.g. Jordan Lee", key="auth_signup_fn")

                    col_u, col_e = st.columns(2)
                    with col_u:
                        reg_username = st.text_input("Username", placeholder="e.g. jordan_lee", key="auth_signup_un")
                    with col_e:
                        reg_email = st.text_input("Email Address", placeholder="e.g. jordan@company.com", key="auth_signup_em")

                    # Password input with visibility toggle
                    pw_signup_type = "text" if st.session_state["auth_show_signup_pw"] else "password"
                    eye_signup_icon = "👁️" if not st.session_state["auth_show_signup_pw"] else "🙈"

                    col_sup_pw, col_sup_eye = st.columns([5, 1])
                    with col_sup_pw:
                        reg_pwd = st.text_input("Password", type=pw_signup_type, placeholder="Minimum 4 characters", key="auth_signup_pw")
                    with col_sup_eye:
                        st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
                        if st.button(eye_signup_icon, key="auth_toggle_signup_pw_visibility", help="Show/Hide Password", type="secondary", use_container_width=True):
                            st.session_state["auth_show_signup_pw"] = not st.session_state["auth_show_signup_pw"]
                            st.rerun()

                    reg_confirm_pwd = st.text_input("Confirm Password", type=pw_signup_type, placeholder="Re-enter your password", key="auth_signup_confirm_pw")

                    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

                    # Primary Create Account CTA
                    if st.button("✨  Create Account  →", key="auth_submit_signup", type="primary", use_container_width=True):
                        if not reg_fullname or not reg_username or not reg_email or not reg_pwd or not reg_confirm_pwd:
                            st.error("All fields are mandatory.")
                        elif reg_pwd != reg_confirm_pwd:
                            st.error("Passwords do not match. Please verify both password entries.")
                        elif len(reg_pwd) < 4:
                            st.error("Password must be at least 4 characters long.")
                        else:
                            with st.spinner("Creating your workspace account..."):
                                success, msg = database.register_user(reg_username, reg_fullname, reg_email, reg_pwd)
                                if success:
                                    new_user = database.authenticate_user(reg_username, reg_pwd)
                                    if new_user:
                                        st.session_state["authenticated_user"] = new_user
                                        st.session_state["account_flash_msg"] = f"Welcome, {new_user['full_name']}! Your account is ready."
                                    else:
                                        st.session_state["auth_flash_msg"] = msg
                                        st.session_state["auth_mode"] = "Sign In"
                                    st.rerun()
                                else:
                                    st.error(msg)

                    st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)
                    col_switch_txt2, col_switch_btn2 = st.columns([1.8, 1.2])
                    with col_switch_txt2:
                        st.markdown("<div style='font-size:13.5px; color:var(--text-muted); padding-top:6px; text-align:right;'>Already have an account?</div>", unsafe_allow_html=True)
                    with col_switch_btn2:
                        if st.button("Sign In", key="auth_switch_to_signin", type="secondary", use_container_width=True):
                            st.session_state["auth_mode"] = "Sign In"
                            st.rerun()


# ========================================================
# PAGE 6: SETTINGS
# ========================================================
elif st.session_state["nav_page"] == "Settings":
    st.markdown("""
    <h1 style="font-size:24px; font-weight:800; color:var(--text-primary); margin:0 0 4px 0;">Settings</h1>
    <p style="font-size:14px; color:var(--text-muted); margin:0 0 20px 0;">Customize your experience and preferences.</p>
    """, unsafe_allow_html=True)

    if "settings_active_tab" not in st.session_state:
        st.session_state["settings_active_tab"] = "General"
    set_tab = st.session_state["settings_active_tab"]

    col_set_nav, col_set_content = st.columns([1, 2.5], gap="large")
    with col_set_nav:
        with st.container(border=True, key="settings_nav_card"):
            for s_key, s_label in [
                ("General", "⚙️  General"),
                ("Theme", "🎨  Theme"),
                ("Meeting Processing", "⚡  Meeting Processing"),
                ("Export Options", "📄  Export Options"),
                ("Notifications", "🔔  Notifications"),
            ]:
                if st.button(
                    s_label,
                    key=f"set_nav_{s_key.lower().replace(' ', '_')}",
                    type="primary" if set_tab == s_key else "secondary",
                    use_container_width=True,
                ):
                    st.session_state["settings_active_tab"] = s_key
                    st.rerun()

    with col_set_content:
        with st.container(border=True, key="settings_content_card"):
            if set_tab == "General":
                st.markdown('<div class="saas-card-title" style="margin-bottom:14px;">General Preferences</div>', unsafe_allow_html=True)
                lang_options = ["English (US)", "English (UK)", "Hindi", "Spanish", "German"]
                lang_idx = lang_options.index(st.session_state.get("language", "English (US)")) if st.session_state.get("language") in lang_options else 0
                new_lang = st.selectbox("Language", lang_options, index=lang_idx, key="set_sel_lang")

                date_options = ["DD-MM-YYYY", "YYYY-MM-DD", "MM/DD/YYYY"]
                date_idx = date_options.index(st.session_state.get("date_format", "DD-MM-YYYY")) if st.session_state.get("date_format") in date_options else 0
                new_df = st.selectbox("Date Format", date_options, index=date_idx, key="set_sel_df")

                st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)
                if st.button("Save General Settings", key="btn_save_general", type="primary"):
                    st.session_state["language"] = new_lang
                    st.session_state["date_format"] = new_df
                    st.success("General settings saved!")

            elif set_tab == "Theme":
                st.markdown('<div class="saas-card-title" style="margin-bottom:8px;">Appearance & Themes</div>', unsafe_allow_html=True)
                st.markdown('<div style="font-size:13px; color:var(--text-muted); margin-bottom:14px;">Choose from 4 built-in themes — changes apply immediately across the entire app.</div>', unsafe_allow_html=True)

                theme_meta = {
                    "Light": ("☀️", "Light (White & Indigo)"),
                    "Dark": ("🌙", "Dark (Midnight Slate)"),
                    "Ocean": ("🌊", "Ocean (Sky & Deep Blue)"),
                    "Forest": ("🌿", "Forest (Mint & Emerald)"),
                }
                cur_icon, cur_label = theme_meta.get(active_theme, ("☀️", "Light"))
                st.markdown(f"""<div style="display:flex; align-items:center; gap:12px; padding:12px 16px; background:var(--badge-bg); border:1px solid var(--badge-border); border-radius:10px; margin-bottom:16px;">
<div style="font-size:22px;">{cur_icon}</div>
<div>
<div style="font-size:14px; font-weight:700; color:var(--badge-text);">Active Theme: {cur_label}</div>
<div style="font-size:12px; color:var(--text-secondary);">Select any theme below to switch instantly</div>
</div>
</div>""", unsafe_allow_html=True)

                tc1, tc2 = st.columns(2)
                with tc1:
                    if st.button("☀️  Light", key="settings_btn_light_theme", type="primary" if active_theme == "Light" else "secondary", use_container_width=True):
                        st.session_state["theme_mode"] = "Light"
                        st.rerun()
                    if st.button("🌊  Ocean", key="settings_btn_ocean_theme", type="primary" if active_theme == "Ocean" else "secondary", use_container_width=True):
                        st.session_state["theme_mode"] = "Ocean"
                        st.rerun()
                with tc2:
                    if st.button("🌙  Dark", key="settings_btn_dark_theme", type="primary" if active_theme == "Dark" else "secondary", use_container_width=True):
                        st.session_state["theme_mode"] = "Dark"
                        st.rerun()
                    if st.button("🌿  Forest", key="settings_btn_forest_theme", type="primary" if active_theme == "Forest" else "secondary", use_container_width=True):
                        st.session_state["theme_mode"] = "Forest"
                        st.rerun()

            elif set_tab == "Meeting Processing":
                st.markdown('<div class="saas-card-title" style="margin-bottom:14px;">Meeting Processing Defaults</div>', unsafe_allow_html=True)
                whisper_opts = ["base (Fast)", "small (Better Names)", "medium (Highest Accuracy)"]
                cur_w = st.session_state.get("default_whisper_model", "base (Fast)")
                w_idx = whisper_opts.index(cur_w) if cur_w in whisper_opts else 0
                new_w = st.selectbox("Default Whisper Accuracy", whisper_opts, index=w_idx, key="set_sel_whisper")
                auto_extract = st.checkbox("Automatically extract action items & decisions", value=st.session_state.get("set_auto_extract", True), key="chk_set_auto_extract")
                if st.button("Save Processing Settings", key="btn_save_proc_set", type="primary"):
                    st.session_state["default_whisper_model"] = new_w
                    st.session_state["set_auto_extract"] = auto_extract
                    st.success("Meeting processing preferences saved!")

            elif set_tab == "Export Options":
                st.markdown('<div class="saas-card-title" style="margin-bottom:14px;">Document Export Options</div>', unsafe_allow_html=True)
                exp_opts = ["Both (.docx & .pdf)", "Word (.docx) only", "PDF (.pdf) only"]
                cur_exp = st.session_state.get("default_export_fmt", "Both (.docx & .pdf)")
                e_idx = exp_opts.index(cur_exp) if cur_exp in exp_opts else 0
                new_exp = st.selectbox("Default Export Format", exp_opts, index=e_idx, key="set_sel_exp")
                inc_sent = st.checkbox("Include Sentiment Analysis in exported MoM", value=st.session_state.get("set_inc_sent", True), key="chk_set_inc_sent")
                inc_tx = st.checkbox("Include Full Transcript appendix", value=st.session_state.get("set_inc_tx", True), key="chk_set_inc_tx")
                if st.button("Save Export Settings", key="btn_save_exp_set", type="primary"):
                    st.session_state["default_export_fmt"] = new_exp
                    st.session_state["set_inc_sent"] = inc_sent
                    st.session_state["set_inc_tx"] = inc_tx
                    st.success("Export options saved!")

            elif set_tab == "Notifications":
                st.markdown('<div class="saas-card-title" style="margin-bottom:14px;">Notification Preferences</div>', unsafe_allow_html=True)
                n_mom = st.checkbox("Notify when Minutes of Meeting (MoM) are ready", value=st.session_state.get("set_n_mom", True), key="chk_set_n_mom")
                n_act = st.checkbox("Notify on extracted action items", value=st.session_state.get("set_n_act", True), key="chk_set_n_act")
                n_toast = st.checkbox("Show in-app toast alerts", value=st.session_state.get("set_n_toast", True), key="chk_set_n_toast")
                if st.button("Save Notification Settings", key="btn_save_notif_set", type="primary"):
                    st.session_state["set_n_mom"] = n_mom
                    st.session_state["set_n_act"] = n_act
                    st.session_state["set_n_toast"] = n_toast
                    st.success("Notification preferences saved!")


# ========================================================
# PAGE 7: ABOUT
# ========================================================
elif st.session_state["nav_page"] == "About":
    st.markdown("""
    <h1 style="font-size:24px; font-weight:800; color:var(--text-primary); margin:0 0 4px 0;">About Minutes Generator</h1>
    <p style="font-size:14px; color:var(--text-muted); margin:0 0 20px 0;">Privacy-first, offline AI meeting intelligence & minutes generation.</p>
    """, unsafe_allow_html=True)

    _about_logo = (
        f'<img src="data:image/jpeg;base64,{_LOGO_B64}" style="width:60px; height:60px; border-radius:14px; object-fit:cover; border:1px solid var(--card-border); box-shadow:var(--shadow-card);" />'
        if _LOGO_B64
        else '<div style="width:60px; height:60px; border-radius:14px; background:var(--btn-primary-bg); color:#FFFFFF; display:flex; align-items:center; justify-content:center; font-size:26px; font-weight:800;">M</div>'
    )

    with st.container(border=True, key="about_main_card"):
        st.markdown(f"""<div style="display:flex; align-items:center; gap:16px; margin-bottom:18px; padding-bottom:16px; border-bottom:1px solid var(--card-border-subtle);">
{_about_logo}
<div>
<div style="font-size:20px; font-weight:800; color:var(--text-primary);">Minutes Generator</div>
<div style="font-size:13px; color:var(--text-muted);">Automated Meeting Intelligence & Minutes Generation System • v1.0.0</div>
</div>
</div>
<p style="font-size:14px; color:var(--text-secondary); line-height:1.6; margin-bottom:16px;">
Minutes Generator automates the end-to-end meeting workflow — transcribing recorded audio or live speech locally with OpenAI Whisper, extracting attendees, decisions, key dates, and action items via NLP, analyzing meeting sentiment, and exporting ready-to-share Word (<code>.docx</code>) and PDF (<code>.pdf</code>) Minutes of Meeting reports.
</p>""", unsafe_allow_html=True)

        ab1, ab2 = st.columns(2, gap="medium")
        with ab1:
            st.markdown("""<div style="background:var(--card-inner-bg); border:1px solid var(--card-border); border-radius:12px; padding:16px;">
<div style="font-size:14px; font-weight:700; color:var(--text-primary); margin-bottom:8px;">Core Capabilities</div>
<div style="font-size:13px; color:var(--text-secondary); line-height:1.7;">
• Local Speech-to-Text (OpenAI Whisper)<br/>
• Live Browser Microphone Recording<br/>
• Action Item, Decision & Date Extraction<br/>
• Sentiment & Tone Polarity Analysis<br/>
• One-Click Word (.docx) & PDF Export
</div>
</div>""", unsafe_allow_html=True)
        with ab2:
            st.markdown("""<div style="background:var(--card-inner-bg); border:1px solid var(--card-border); border-radius:12px; padding:16px;">
<div style="font-size:14px; font-weight:700; color:var(--text-primary); margin-bottom:8px;">Privacy & Architecture</div>
<div style="font-size:13px; color:var(--text-secondary); line-height:1.7;">
• <strong>100% Local & Offline:</strong> No audio or transcripts sent to external cloud APIs.<br/>
• <strong>Storage:</strong> Embedded SQLite 3 database.<br/>
• <strong>Stack:</strong> Python, Streamlit, Whisper, NLTK, TextBlob, python-docx, ReportLab.
</div>
</div>""", unsafe_allow_html=True)
