"""About Project Page for AUTO VISION ANPR."""

from __future__ import annotations

import streamlit as st

from styles import render_page_header


def render_about() -> None:
    """Render architecture, problem statement, objectives, tech stack, and roadmap."""
    render_page_header(
        "About AUTO VISION ANPR",
        "Architecture, engineering objectives, technology stack, and intelligent mobility roadmap.",
        badge="SYSTEM ARCHITECTURE & DOCS",
    )

    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.markdown(
            """
            <div class="av-glass-card">
                <h3 style="color:#00F0FF !important; margin-top:0;">🌐 Project Overview</h3>
                <p style="color:#CBD5E1; line-height:1.65;">
                    <strong>AUTO VISION ANPR</strong> is an AI-powered Automatic Number Plate Recognition
                    platform designed specifically for Indian vehicle registration standards. It combines
                    deep learning object detection with multi-pass optical character recognition and
                    deterministic MoRTH/Vahan state &amp; RTO validation to transform raw traffic imagery
                    into structured, auditable vehicle intelligence.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            """
            <div class="av-glass-card">
                <h3 style="color:#A78BFA !important; margin-top:0;">⚠️ Problem Statement</h3>
                <p style="color:#CBD5E1; line-height:1.65;">
                    Indian roadways feature highly diverse license plates—ranging from single-line car plates
                    to two-row stacked two-wheeler and commercial plates, varying typography, HSRP holograms,
                    and challenging lighting. Manual logging at gates, tolls, and campuses is slow and
                    error-prone, while generic OCR fails to separate stacked rows or validate official
                    Indian State and RTO codes.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:1rem;'></div>", unsafe_allow_html=True)

    with st.container(border=True):
        st.markdown("### 🎯 Core Objectives")
        o1, o2 = st.columns(2, gap="medium")
        with o1:
            st.markdown(
                """
                - **Accurate Plate Localization:** Detect vehicle plates reliably using a custom-trained YOLO (`best.pt`) model.
                - **Dual-Format Support:** Handle both **Single-Line** (`AP 05 AB 1234`) and **Double-Line** stacked Indian plates accurately.
                - **Strict Indian Validation:** Resolve State/UT and 2-digit RTO codes only when the registration pattern is valid.
                """
            )
        with o2:
            st.markdown(
                """
                - **Human-in-the-Loop Verification:** Allow instant manual correction of OCR output before committing to SQLite.
                - **Operational Traceability:** Store original, annotated, and cropped images alongside metadata with CSV/Excel export.
                - **Fleet & Registry Control:** Maintain unique vehicle records with duplicate prevention and instant cross-matching.
                """
            )

    st.markdown("### ⚙️ How the System Works")
    steps = [
        ("1. Image Ingestion", "Uploads JPG/JPEG/PNG vehicle frames and normalizes EXIF orientation."),
        ("2. YOLO Detection", "Runs `models/best.pt` to localize plate bounding boxes and confidence scores."),
        ("3. Plate Enhancement", "Applies aspect-ratio analysis, cubic upscaling, CLAHE contrast, and sharpening."),
        ("4. Line-Clustered OCR", "Uses EasyOCR with vertical row clustering to read single-line & double-line plates."),
        ("5. State & SQLite Sync", "Validates Indian State/RTO codes, cross-checks registry, and persists to SQLite."),
    ]
    scols = st.columns(5, gap="small")
    for col, (title, desc) in zip(scols, steps):
        with col:
            st.markdown(
                f"""
                <div class="av-glass-card" style="padding:1rem;">
                    <div style="font-weight:700; color:#00F0FF; font-size:0.95rem; margin-bottom:0.35rem;">{title}</div>
                    <div style="color:#94A3B8; font-size:0.84rem; line-height:1.5;">{desc}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("<div style='height:1rem;'></div>", unsafe_allow_html=True)
    st.markdown("### 🧩 Technologies Used")
    techs = [
        ("Python 3.11", "Core backend & orchestration"),
        ("Streamlit", "Interactive dark AI web interface"),
        ("Ultralytics YOLO", "Custom `best.pt` plate detection"),
        ("OpenCV", "Image preprocessing & bounding boxes"),
        ("EasyOCR", "Deep learning text extraction"),
        ("SQLite", "ACID local persistence for detections & fleet"),
        ("Pandas & Altair", "Data filtering, analytics & charts"),
        ("CSV / OpenXML", "Zero-dependency Excel & CSV reporting"),
    ]
    for idx in range(0, len(techs), 4):
        tcols = st.columns(4, gap="medium")
        for col, (name, role) in zip(tcols, techs[idx : idx + 4]):
            with col:
                st.markdown(
                    f"""
                    <div class="av-kpi-card" style="padding:0.9rem 1rem;">
                        <div style="font-family:'Space Grotesk',sans-serif; font-weight:700; color:#F8FAFC; font-size:1.02rem;">{name}</div>
                        <div style="color:#94A3B8; font-size:0.82rem; margin-top:0.2rem;">{role}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)

    with st.container(border=True):
        st.markdown("### 🚀 Future Enhancements")
        st.markdown(
            """
            - **Real-Time RTSP / CCTV Video Streams:** Continuous frame sampling with plate deduplication across consecutive frames.
            - **Edge Hardware Acceleration:** Export `best.pt` to ONNX / TensorRT for NVIDIA Jetson and smart toll gantry deployment.
            - **Automated Boom Barrier & Fastag Integration:** Trigger smart gate relays automatically for whitelisted campus/parking vehicles.
            - **Multi-Attribute Vehicle Analytics:** Classify vehicle color, body type, and traffic violations (no-helmet / overspeeding) alongside ANPR.
            """
        )
