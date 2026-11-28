"""Detection History Page for AUTO VISION ANPR."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

import streamlit as st

from database import ANPRDatabase
from exporter import dataframe_to_csv_bytes, dataframe_to_excel_bytes
from styles import render_page_header, render_plate_pill


def _show_saved_image(path_str: str, caption: str) -> None:
    if path_str and Path(path_str).exists():
        st.image(path_str, caption=caption, use_container_width=True)
    else:
        st.caption(f"{caption}: image file unavailable")


def render_history(db: ANPRDatabase) -> None:
    """Render searchable, filterable detection history with image inspection and exports."""
    render_page_header(
        "Detection History & Audit Log",
        "Search, filter, inspect plate imagery, delete records, or export reports to CSV and Excel.",
        badge="SQLITE AUDIT ARCHIVE",
    )

    states = ["All"] + db.get_distinct_detection_states()

    with st.container(border=True):
        f1, f2, f3, f4 = st.columns([1.4, 1.0, 0.9, 1.2], gap="medium")
        with f1:
            search_query = st.text_input(
                "🔍 Search Registration Number",
                placeholder="e.g., AP 05 or 1234",
                key="hist_search",
            )
        with f2:
            selected_state = st.selectbox("Filter by State", options=states, key="hist_state")
        with f3:
            selected_format = st.selectbox(
                "Filter by Plate Type",
                options=["All", "Single Line", "Double Line"],
                key="hist_format",
            )
        with f4:
            use_date_filter = st.checkbox("Filter by Date Range", value=False, key="hist_use_date")
            if use_date_filter:
                dcol1, dcol2 = st.columns(2)
                with dcol1:
                    date_from = st.date_input("From", value=date.today(), key="hist_from")
                with dcol2:
                    date_to = st.date_input("To", value=date.today(), key="hist_to")
            else:
                date_from = None
                date_to = None

    df = db.get_detections(
        search=search_query,
        state=selected_state,
        plate_format=selected_format,
        date_from=date_from.isoformat() if date_from else None,
        date_to=date_to.isoformat() if date_to else None,
    )

    # Export & Clear Toolbar
    exp_df = df.drop(
        columns=["canonical_reg", "original_image_path", "annotated_image_path", "cropped_image_path"],
        errors="ignore",
    )
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    t1, t2, t3, t4 = st.columns([1.2, 1.0, 1.0, 1.5], gap="medium")
    with t1:
        st.markdown(
            f"<div style='padding-top:0.5rem; color:#CBD5E1;'>Showing <strong>{len(df)}</strong> record(s)</div>",
            unsafe_allow_html=True,
        )
    with t2:
        st.download_button(
            "⬇️ Export CSV",
            data=dataframe_to_csv_bytes(exp_df),
            file_name=f"autovision_anpr_history_{stamp}.csv",
            mime="text/csv",
            use_container_width=True,
            disabled=df.empty,
        )
    with t3:
        st.download_button(
            "📊 Export Excel (.xlsx)",
            data=dataframe_to_excel_bytes(exp_df, sheet_name="Detection_History"),
            file_name=f"autovision_anpr_history_{stamp}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
            disabled=df.empty,
        )
    with t4:
        with st.popover("🗑️ Clear History", use_container_width=True):
            st.warning("This permanently deletes all saved detection rows and stored plate images.")
            confirm_clear = st.checkbox("Yes, delete entire history", key="confirm_clear_history")
            if st.button(
                "Confirm Clear All",
                use_container_width=True,
                disabled=not confirm_clear,
                key="btn_clear_all_history",
            ):
                removed = db.clear_detections()
                st.success(f"Cleared {removed} detection record(s).")
                st.rerun()

    if df.empty:
        st.info("No detection records match the current filters.")
        return

    # Main table
    table_cols = [
        "id",
        "registration_number",
        "country",
        "state",
        "state_code",
        "rto_code",
        "plate_format",
        "ocr_confidence",
        "yolo_confidence",
        "detected_at",
    ]
    st.dataframe(
        df[table_cols].rename(
            columns={
                "id": "ID",
                "registration_number": "Registration Number",
                "country": "Country",
                "state": "State / UT",
                "state_code": "Code",
                "rto_code": "RTO",
                "plate_format": "Plate Type",
                "ocr_confidence": "OCR Conf (%)",
                "yolo_confidence": "YOLO Conf (%)",
                "detected_at": "Detected At",
            }
        ),
        use_container_width=True,
        hide_index=True,
    )

    # Record Inspector
    st.markdown("### 🔬 Detection Record Inspector")
    records = df.to_dict(orient="records")
    selected_record = st.selectbox(
        "Select a detection record to view details and images:",
        options=records,
        format_func=lambda r: (
            f"#{r['id']} | {r['registration_number']} | {r['state']} | "
            f"{r['plate_format']} | {r['detected_at']}"
        ),
        key="hist_selected_record",
    )

    if selected_record:
        with st.container(border=True):
            meta_col, act_col = st.columns([3.2, 1.0])
            with meta_col:
                st.markdown(render_plate_pill(selected_record["registration_number"]), unsafe_allow_html=True)
                st.markdown(
                    f"""
                    <div style="margin-top:0.75rem; color:#CBD5E1; font-size:0.92rem; line-height:1.7;">
                        <strong>Country:</strong> {selected_record['country']} &nbsp;|&nbsp;
                        <strong>State:</strong> {selected_record['state']} ({selected_record['state_code'] or '—'}) &nbsp;|&nbsp;
                        <strong>RTO Code:</strong> {selected_record['rto_code'] or '—'}<br/>
                        <strong>Plate Format:</strong> {selected_record['plate_format']} &nbsp;|&nbsp;
                        <strong>OCR Confidence:</strong> {selected_record['ocr_confidence']:.1f}% &nbsp;|&nbsp;
                        <strong>YOLO Confidence:</strong> {selected_record['yolo_confidence']:.1f}%<br/>
                        <strong>Raw OCR:</strong> <code>{selected_record['raw_ocr_text'] or '—'}</code> &nbsp;|&nbsp;
                        <strong>Timestamp:</strong> {selected_record['detected_at']}
                        {f"<br/><strong>Notes:</strong> {selected_record['notes']}" if selected_record.get('notes') else ""}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with act_col:
                if st.button(
                    "🗑️ Delete Record",
                    use_container_width=True,
                    key=f"del_det_{selected_record['id']}",
                ):
                    db.delete_detection(int(selected_record["id"]))
                    st.success(f"Deleted record #{selected_record['id']}.")
                    st.rerun()

            st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)
            img_c1, img_c2, img_c3 = st.columns(3, gap="medium")
            with img_c1:
                _show_saved_image(selected_record.get("original_image_path", ""), "Original Image")
            with img_c2:
                _show_saved_image(selected_record.get("annotated_image_path", ""), "Detected Bounding Box")
            with img_c3:
                _show_saved_image(selected_record.get("cropped_image_path", ""), "Cropped Plate")
