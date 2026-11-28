"""AUTO VISION ANPR — Main Streamlit Application Entry Point."""

from __future__ import annotations

import streamlit as st

st.set_page_config(
    page_title="AUTO VISION ANPR | AI Indian Number Plate Recognition",
    page_icon="🚘",
    layout="wide",
    initial_sidebar_state="expanded",
)

from database import ANPRDatabase
from detector import DEFAULT_MODEL_PATH, get_model_status
from styles import inject_theme
from ui.about import render_about
from ui.dashboard import render_dashboard
from ui.history import render_history
from ui.home import render_home
from ui.recognize import render_recognize
from ui.vehicles import render_vehicles

PAGES = [
    ("Home", "🏠 Home"),
    ("Dashboard", "📊 Dashboard"),
    ("Number Plate Recognition", "🔍 Number Plate Recognition"),
    ("Detection History", "🗂️ Detection History"),
    ("Manage Vehicles", "🚘 Manage Vehicles"),
    ("About Project", "ℹ️ About Project"),
]


@st.cache_resource
def get_database() -> ANPRDatabase:
    return ANPRDatabase()


def main() -> None:
    inject_theme()
    db = get_database()

    if "nav_page" not in st.session_state:
        st.session_state["nav_page"] = "Home"

    page_keys = [p[0] for p in PAGES]
    page_labels = {k: lbl for k, lbl in PAGES}

    with st.sidebar:
        st.markdown(
            """
            <div style="padding:0.4rem 0.2rem 0.9rem 0.2rem; border-bottom:1px solid rgba(0,212,255,0.16); margin-bottom:0.9rem;">
                <div style="font-family:'Space Grotesk',sans-serif; font-size:1.35rem; font-weight:700;
                            background:linear-gradient(90deg, #FFFFFF, #00F0FF);
                            -webkit-background-clip:text; -webkit-text-fill-color:transparent;">
                    AUTO VISION ANPR
                </div>
                <div style="font-size:0.75rem; color:#94A3B8; letter-spacing:0.06em; margin-top:0.15rem;">
                    INTELLIGENT MOBILITY SUITE
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        selected_page = st.radio(
            "Navigation",
            options=page_keys,
            index=page_keys.index(st.session_state["nav_page"])
            if st.session_state["nav_page"] in page_keys
            else 0,
            format_func=lambda k: page_labels[k],
            label_visibility="collapsed",
        )
        if selected_page != st.session_state["nav_page"]:
            st.session_state["nav_page"] = selected_page
            st.rerun()

        st.markdown("<div style='height:1.1rem;'></div>", unsafe_allow_html=True)

        # Live System Status Panel in Sidebar
        model_info = get_model_status(DEFAULT_MODEL_PATH)
        stats = db.get_dashboard_stats()
        model_badge = (
            '<span class="av-chip av-chip-green">YOLO READY</span>'
            if model_info["exists"]
            else '<span class="av-chip av-chip-amber">WEIGHTS NEEDED</span>'
        )
        st.markdown(
            f"""
            <div class="av-glass-card" style="padding:0.9rem 1rem;">
                <div style="font-size:0.72rem; color:#94A3B8; text-transform:uppercase; letter-spacing:0.08em; margin-bottom:0.45rem;">
                    SYSTEM TELEMETRY
                </div>
                <div style="margin-bottom:0.55rem;">{model_badge}</div>
                <div style="font-size:0.82rem; color:#CBD5E1; line-height:1.6;">
                    Detections Logged: <strong>{stats['total_detections']}</strong><br/>
                    Registered Fleet: <strong>{stats['registered_vehicles_count']}</strong><br/>
                    Active States: <strong>{stats['registered_states_count']}</strong>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    active = st.session_state["nav_page"]
    if active == "Home":
        render_home()
    elif active == "Dashboard":
        render_dashboard(db)
    elif active == "Number Plate Recognition":
        render_recognize(db)
    elif active == "Detection History":
        render_history(db)
    elif active == "Manage Vehicles":
        render_vehicles(db)
    elif active == "About Project":
        render_about()


if __name__ == "__main__":
    main()
