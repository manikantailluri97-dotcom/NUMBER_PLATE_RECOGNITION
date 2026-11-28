"""Number Plate Recognition Page for AUTO VISION ANPR."""

from __future__ import annotations

import html
from pathlib import Path

import numpy as np
import streamlit as st
from PIL import Image, ImageOps

from database import ANPRDatabase
from detector import DEFAULT_MODEL_PATH, detect_and_recognize, get_model_status
from indian_plates import parse_indian_plate
from styles import render_page_header, render_plate_pill


def render_recognize(db: ANPRDatabase) -> None:
    """Render image upload, YOLO+EasyOCR inference, manual correction, and SQLite save."""
    render_page_header(
        "AI Number Plate Recognition",
        "Upload a vehicle image to localize single-line or double-line Indian plates with YOLO and extract registration details via EasyOCR.",
        badge="YOLO + EASYOCR ENGINE",
    )

    model_status = get_model_status(DEFAULT_MODEL_PATH)

    if not model_status["exists"]:
        st.warning(
            f"**Trained YOLO model not found at `{DEFAULT_MODEL_PATH}`.** "
            "Place your existing trained `best.pt` weights file inside `ANPR_Project/models/best.pt`, "
            "or upload it below to enable live plate detection."
        )
        with st.expander("📦 Upload existing `best.pt` weights file", expanded=True):
            weights_file = st.file_uploader(
                "Select trained YOLO weights (.pt)",
                type=["pt"],
                key="yolo_weights_uploader",
            )
            if weights_file is not None:
                DEFAULT_MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
                Path(DEFAULT_MODEL_PATH).write_bytes(weights_file.getbuffer())
                st.success(f"Saved weights to `{DEFAULT_MODEL_PATH}`. Reloading...")
                st.rerun()
    else:
        st.markdown(
            f"""
            <div style="display:flex; align-items:center; gap:0.75rem; margin-bottom:1rem;
                        padding:0.65rem 1rem; border-radius:12px;
                        background:rgba(16,185,129,0.10); border:1px solid rgba(16,185,129,0.35);">
                <span class="av-chip av-chip-green">MODEL READY</span>
                <span style="color:#CBD5E1; font-size:0.9rem;">
                    Active YOLO weights: <code>models/best.pt</code> ({model_status['size_mb']} MB)
                </span>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Controls bar
    with st.container(border=True):
        ctrl1, ctrl2, ctrl3 = st.columns([1.4, 1.0, 1.0], gap="medium")
        with ctrl1:
            uploaded_img = st.file_uploader(
                "Upload Vehicle Image (JPG, JPEG, PNG)",
                type=["jpg", "jpeg", "png"],
                key="anpr_image_upload",
            )
        with ctrl2:
            conf_threshold = st.slider(
                "YOLO Confidence Threshold",
                min_value=0.10,
                max_value=0.90,
                value=0.25,
                step=0.05,
                help="Minimum confidence required for YOLO plate bounding boxes.",
            )
        with ctrl3:
            format_mode = st.selectbox(
                "Plate Format Mode",
                options=["Auto Detect", "Single Line", "Double Line"],
                index=0,
                help="Auto Detect inspects aspect ratio and EasyOCR line geometry.",
            )

    if uploaded_img is None:
        st.markdown(
            """
            <div class="av-glass-card" style="text-align:center; padding:2.5rem 1.5rem; margin-top:0.8rem;">
                <div style="font-size:2.3rem; margin-bottom:0.45rem;">📷</div>
                <h3 style="margin-bottom:0.35rem;">Awaiting Vehicle Image</h3>
                <p style="color:#94A3B8; max-width:560px; margin:0 auto;">
                    Upload a front or rear vehicle photo (JPG, JPEG, or PNG) above. The pipeline will
                    localize the license plate, classify Single-Line vs Double-Line layout, extract characters
                    using EasyOCR, and resolve Indian State &amp; RTO codes.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    # Load and normalize orientation
    pil_image = ImageOps.exif_transpose(Image.open(uploaded_img)).convert("RGB")
    original_rgb = np.array(pil_image)

    if not model_status["exists"]:
        st.image(original_rgb, caption="Uploaded Vehicle Image (awaiting models/best.pt)", use_container_width=True)
        return

    forced_fmt = None if format_mode == "Auto Detect" else format_mode
    cache_key = (uploaded_img.name, uploaded_img.size, round(conf_threshold, 2), format_mode)

    if st.session_state.get("last_anpr_key") != cache_key:
        with st.spinner("Running YOLO plate detection and EasyOCR recognition..."):
            try:
                pipeline_result = detect_and_recognize(
                    original_rgb,
                    model_path=DEFAULT_MODEL_PATH,
                    conf_threshold=conf_threshold,
                    forced_format=forced_fmt,
                )
            except Exception as exc:
                st.error(f"Recognition failed: {exc}")
                return
        st.session_state["last_anpr_key"] = cache_key
        st.session_state["last_anpr_result"] = pipeline_result
        st.session_state["last_saved_plate_key"] = None
    else:
        pipeline_result = st.session_state["last_anpr_result"]

    # Visual Stage: Original vs Bounding Box vs Cropped
    st.markdown("### 🖼️ Detection Visual Pipeline")
    vis1, vis2 = st.columns(2, gap="large")
    with vis1:
        with st.container(border=True):
            st.markdown("**Original Vehicle Image**")
            st.image(pipeline_result.original_rgb, use_container_width=True)
    with vis2:
        with st.container(border=True):
            st.markdown("**YOLO Plate Localization (Bounding Box)**")
            st.image(pipeline_result.annotated_rgb, use_container_width=True)

    if not pipeline_result.plates:
        st.warning(
            "No number plate was detected at the current confidence threshold. "
            "Try lowering the **YOLO Confidence Threshold** slider or uploading a clearer image."
        )
        return

    # Plate selector if multiple detections
    if len(pipeline_result.plates) > 1:
        labels = [
            f"Plate #{p.plate_index + 1} — {p.recognized_text or 'Unparsed'} (YOLO {p.yolo_confidence:.1f}%)"
            for p in pipeline_result.plates
        ]
        selected_idx = st.selectbox(
            f"Detected {len(pipeline_result.plates)} plates in image — select one to inspect:",
            options=list(range(len(pipeline_result.plates))),
            format_func=lambda i: labels[i],
        )
    else:
        selected_idx = 0

    candidate = pipeline_result.plates[selected_idx]

    st.markdown("### 🔎 Extracted Plate & Verification")
    crop_col, detail_col = st.columns([1.0, 1.35], gap="large")

    with crop_col:
        with st.container(border=True):
            st.markdown("**Cropped Number Plate**")
            st.image(candidate.cropped_rgb, use_container_width=True)
            st.caption(
                f"Raw EasyOCR Output: `{candidate.raw_ocr_text or '—'}`  |  "
                f"YOLO Confidence: **{candidate.yolo_confidence:.1f}%**  |  "
                f"OCR Confidence: **{candidate.ocr_confidence:.1f}%**"
            )

    with detail_col:
        with st.container(border=True):
            edit_key = f"reg_edit_{cache_key}_{selected_idx}"
            fmt_key = f"fmt_edit_{cache_key}_{selected_idx}"

            st.markdown("**Manual Correction & Metadata**")
            corrected_reg = st.text_input(
                "Registration Number (editable)",
                value=candidate.recognized_text,
                key=edit_key,
                help="Correct any OCR misread characters before saving. State & RTO update automatically.",
            )

            # Live parse of the current text (without forcing invalid codes)
            live_parsed = parse_indian_plate(corrected_reg, allow_ocr_repair=False)
            final_reg_display = live_parsed.normalized or corrected_reg.strip().upper()

            selected_format = st.selectbox(
                "Plate Format",
                options=["Single Line", "Double Line"],
                index=0 if candidate.plate_format == "Single Line" else 1,
                key=fmt_key,
            )

            st.markdown(render_plate_pill(final_reg_display), unsafe_allow_html=True)
            st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)

            # Metadata summary grid
            rto_display = live_parsed.rto_code if live_parsed.rto_code else "—"
            state_display = (
                f"{live_parsed.state} ({live_parsed.state_code})"
                if live_parsed.is_valid and live_parsed.state_code
                else "Unidentified (Invalid/Incomplete Code)"
            )
            valid_chip = (
                '<span class="av-chip av-chip-green">Valid Indian Format</span>'
                if live_parsed.is_valid
                else '<span class="av-chip av-chip-amber">Unverified Format</span>'
            )

            st.markdown(
                f"""
                <div style="display:grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap:0.65rem;">
                    <div class="av-glass-card" style="padding:0.75rem 0.9rem;">
                        <div style="font-size:0.74rem; color:#94A3B8; text-transform:uppercase;">Country</div>
                        <div style="font-size:1.05rem; font-weight:700; color:#F8FAFC;">{html.escape(live_parsed.country)}</div>
                    </div>
                    <div class="av-glass-card" style="padding:0.75rem 0.9rem;">
                        <div style="font-size:0.74rem; color:#94A3B8; text-transform:uppercase;">State / UT</div>
                        <div style="font-size:1.05rem; font-weight:700; color:#00F0FF;">{html.escape(state_display)}</div>
                    </div>
                    <div class="av-glass-card" style="padding:0.75rem 0.9rem;">
                        <div style="font-size:0.74rem; color:#94A3B8; text-transform:uppercase;">RTO Code</div>
                        <div style="font-size:1.05rem; font-weight:700; color:#F8FAFC;">{html.escape(rto_display)}</div>
                    </div>
                    <div class="av-glass-card" style="padding:0.75rem 0.9rem;">
                        <div style="font-size:0.74rem; color:#94A3B8; text-transform:uppercase;">OCR Confidence</div>
                        <div style="font-size:1.05rem; font-weight:700; color:#F8FAFC;">{candidate.ocr_confidence:.1f}%</div>
                    </div>
                </div>
                <div style="margin-top:0.65rem; display:flex; gap:0.5rem; align-items:center;">
                    {valid_chip}
                    <span class="av-chip av-chip-purple">{html.escape(selected_format)}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # Registry cross-reference check
            matched_vehicle = db.find_vehicle_by_registration(final_reg_display)
            if matched_vehicle:
                st.info(
                    f"**Registry Match Found:** Owner `{matched_vehicle['owner_name'] or 'N/A'}` · "
                    f"Type `{matched_vehicle['vehicle_type']}` · Status `{matched_vehicle['status']}`"
                )

            notes_input = st.text_input(
                "Detection Notes (optional)",
                placeholder="e.g., Main Gate Entry, Camera #2",
                key=f"notes_{cache_key}_{selected_idx}",
            )

            if st.button("💾 Save Detection", use_container_width=True, key=f"save_btn_{selected_idx}"):
                if not final_reg_display:
                    st.error("Please enter a valid registration number before saving.")
                else:
                    try:
                        rec_id = db.save_detection(
                            registration_number=final_reg_display,
                            plate_format=selected_format,
                            ocr_confidence=candidate.ocr_confidence,
                            yolo_confidence=candidate.yolo_confidence,
                            raw_ocr_text=candidate.raw_ocr_text,
                            original_rgb=pipeline_result.original_rgb,
                            annotated_rgb=pipeline_result.annotated_rgb,
                            cropped_rgb=candidate.cropped_rgb,
                            notes=notes_input,
                        )
                        st.success(
                            f"Detection **#{rec_id}** saved to SQLite for **{final_reg_display}**!"
                        )
                    except Exception as exc:
                        st.error(f"Could not save detection: {exc}")
