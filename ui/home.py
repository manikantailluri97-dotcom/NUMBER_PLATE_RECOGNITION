"""Home Page for AUTO VISION ANPR."""

from __future__ import annotations

import streamlit as st

from styles import hero_hud_svg


def render_home() -> None:
    """Render the dark automotive AI landing hero, features, and plate showcase."""
    col_left, col_right = st.columns([1.22, 1.0], gap="large")

    with col_left:
        st.markdown(
            """
            <div class="av-hero">
                <span class="av-chip av-chip-cyan av-pulse">AI-POWERED INDIAN ANPR PLATFORM</span>
                <div class="av-hero-title">AUTO VISION ANPR</div>
                <div class="av-hero-tagline">
                    Smart Detection. Accurate Recognition. Intelligent Mobility.
                </div>
                <p style="color:#CBD5E1; font-size:1.0rem; line-height:1.65; margin-bottom:0.8rem;">
                    An intelligent Automatic Number Plate Recognition platform engineered for Indian
                    roadways. Combining custom-trained <strong>YOLO</strong> deep learning localization,
                    <strong>OpenCV</strong> adaptive enhancement, and geometry-aware <strong>EasyOCR</strong>
                    parsing, AUTO VISION ANPR accurately reads both single-line and double-line Indian
                    registration plates and resolves official State and RTO codes in real time.
                </p>
                <div style="display:flex; flex-wrap:wrap; gap:0.5rem; margin-top:1rem;">
                    <span class="av-chip av-chip-cyan">YOLO Plate Localization</span>
                    <span class="av-chip av-chip-purple">Single &amp; Double Line OCR</span>
                    <span class="av-chip av-chip-green">Indian State &amp; RTO Intelligence</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        bcol1, bcol2, _ = st.columns([1.15, 1.15, 1.4])
        with bcol1:
            if st.button("🚀 Get Started", use_container_width=True, key="hero_get_started"):
                st.session_state["nav_page"] = "Number Plate Recognition"
                st.rerun()
        with bcol2:
            if st.button("📊 View Dashboard", use_container_width=True, key="hero_dashboard", type="secondary"):
                st.session_state["nav_page"] = "Dashboard"
                st.rerun()

    with col_right:
        st.markdown(hero_hud_svg(), unsafe_allow_html=True)
        st.markdown(
            """
            <div class="av-glass-card" style="margin-top:0.9rem; padding:1rem 1.2rem;">
                <div style="font-size:0.78rem; color:#00F0FF; font-weight:700; letter-spacing:0.08em; margin-bottom:0.45rem;">
                    SUPPORTED INDIAN REGISTRATION FORMATS
                </div>
                <div style="display:flex; flex-wrap:wrap; gap:0.55rem; align-items:center;">
                    <span class="av-chip av-chip-cyan" style="font-family:'JetBrains Mono',monospace;">AP 05 AB 1234</span>
                    <span class="av-chip av-chip-cyan" style="font-family:'JetBrains Mono',monospace;">TS 09 CD 5678</span>
                    <span class="av-chip av-chip-cyan" style="font-family:'JetBrains Mono',monospace;">KA 03 MN 1234</span>
                    <span class="av-chip av-chip-purple" style="font-family:'JetBrains Mono',monospace;">TN 10 XY 9876</span>
                    <span class="av-chip av-chip-purple" style="font-family:'JetBrains Mono',monospace;">MH 12 AB 4567</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:1.4rem;'></div>", unsafe_allow_html=True)
    st.markdown("### ⚡ Platform Capabilities")

    features = [
        (
            "🎯",
            "Precision YOLO Localization",
            "Detects license plates across varying lighting, angles, and traffic backgrounds using your trained YOLO weights (`models/best.pt`).",
        ),
        (
            "🔠",
            "Single & Double-Line OCR",
            "Vertical line-clustering and multi-pass CLAHE enhancement handle both standard car plates and stacked two-wheeler / commercial plates.",
        ),
        (
            "🗺️",
            "Indian State & RTO Resolver",
            "Validates official MoRTH/Vahan syntax and maps all 36 Indian States and Union Territories along with 2-digit RTO jurisdiction codes.",
        ),
        (
            "📈",
            "Live Telemetry Dashboard",
            "Visualizes total detections, today's volume, single vs. double-line ratios, and state-wise distributions from live SQLite records.",
        ),
        (
            "🗂️",
            "Audit History & Export",
            "Search, filter by state, date, or format, inspect cropped vs. original imagery, and export clean reports to CSV or Excel (.xlsx).",
        ),
        (
            "🚘",
            "Vehicle Registry Control",
            "Maintain an authoritative fleet/vehicle registry with duplicate-plate protection, status tagging, and instant detection cross-matching.",
        ),
    ]

    for row_idx in range(0, len(features), 3):
        cols = st.columns(3, gap="medium")
        for col, (icon, title, desc) in zip(cols, features[row_idx : row_idx + 3]):
            with col:
                st.markdown(
                    f"""
                    <div class="av-glass-card">
                        <div style="font-size:1.75rem; margin-bottom:0.45rem;">{icon}</div>
                        <div style="font-family:'Space Grotesk',sans-serif; font-size:1.08rem; font-weight:700; color:#F8FAFC; margin-bottom:0.4rem;">
                            {title}
                        </div>
                        <div style="color:#94A3B8; font-size:0.9rem; line-height:1.55;">
                            {desc}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        st.markdown("<div style='height:0.9rem;'></div>", unsafe_allow_html=True)
