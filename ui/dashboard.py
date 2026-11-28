"""Analytics Dashboard Page for AUTO VISION ANPR."""

from __future__ import annotations

import altair as alt
import streamlit as st

from database import ANPRDatabase
from styles import render_kpi_card, render_page_header


def _style_altair_chart(chart: alt.Chart) -> alt.Chart:
    return (
        chart.configure(background="transparent")
        .configure_axis(
            labelColor="#94A3B8",
            titleColor="#CBD5E1",
            gridColor="rgba(0, 212, 255, 0.10)",
            domainColor="rgba(0, 212, 255, 0.25)",
        )
        .configure_legend(
            labelColor="#CBD5E1",
            titleColor="#E2E8F0",
        )
        .configure_view(strokeWidth=0)
    )


def render_dashboard(db: ANPRDatabase) -> None:
    """Render live KPI cards and Altair analytics charts from SQLite."""
    render_page_header(
        "Operational Analytics Dashboard",
        "Real-time detection metrics, state distributions, and plate-format telemetry.",
        badge="LIVE SQLITE TELEMETRY",
    )

    stats = db.get_dashboard_stats()

    c1, c2, c3, c4, c5 = st.columns(5, gap="medium")
    with c1:
        render_kpi_card("Total Vehicles Detected", f"{stats['total_detections']:,}", "All saved scans", "🚘")
    with c2:
        render_kpi_card("Today's Detections", f"{stats['today_detections']:,}", "Current day activity", "⚡")
    with c3:
        render_kpi_card("Single-Line Plates", f"{stats['single_line_count']:,}", "Standard horizontal", "➖")
    with c4:
        render_kpi_card("Double-Line Plates", f"{stats['double_line_count']:,}", "Two-row stacked", "🟰")
    with c5:
        render_kpi_card("Registered States", f"{stats['registered_states_count']:,}", "Distinct Indian states", "🗺️")

    st.markdown("<div style='height:1.25rem;'></div>", unsafe_allow_html=True)

    if stats["total_detections"] == 0:
        st.markdown(
            """
            <div class="av-glass-card" style="text-align:center; padding:2.4rem 1.5rem;">
                <div style="font-size:2.2rem; margin-bottom:0.5rem;">📡</div>
                <h3 style="margin-bottom:0.35rem;">No Detections Recorded Yet</h3>
                <p style="color:#94A3B8; max-width:560px; margin:0 auto 1rem auto;">
                    Your SQLite database currently contains 0 detection records. Run an image through
                    <strong>Number Plate Recognition</strong> and save the result to populate real-time charts.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown("<div style='height:0.8rem;'></div>", unsafe_allow_html=True)
        _, mid, _ = st.columns([1.4, 1, 1.4])
        with mid:
            if st.button("🔍 Go to Number Plate Recognition", use_container_width=True):
                st.session_state["nav_page"] = "Number Plate Recognition"
                st.rerun()
        return

    # Row 1: Daily Detection Activity + Single vs Double Line Donut
    col_daily, col_fmt = st.columns([1.65, 1.0], gap="large")

    with col_daily:
        with st.container(border=True):
            st.markdown("#### 📈 Daily Detection Activity")
            daily_df = stats["daily_activity_df"]
            if daily_df.empty:
                st.info("No dated activity available yet.")
            else:
                base = alt.Chart(daily_df).encode(
                    x=alt.X("date:T", title="Date", axis=alt.Axis(format="%b %d")),
                    y=alt.Y("detections:Q", title="Detections", axis=alt.Axis(tickMinStep=1)),
                    tooltip=[
                        alt.Tooltip("date:T", title="Date", format="%Y-%m-%d"),
                        alt.Tooltip("detections:Q", title="Detections"),
                    ],
                )
                area = base.mark_area(
                    line={"color": "#00F0FF", "width": 2.5},
                    color=alt.Gradient(
                        gradient="linear",
                        stops=[
                            alt.GradientStop(color="rgba(0, 240, 255, 0.45)", offset=0),
                            alt.GradientStop(color="rgba(124, 58, 237, 0.05)", offset=1),
                        ],
                        x1=1,
                        x2=1,
                        y1=1,
                        y2=0,
                    ),
                )
                points = base.mark_circle(size=75, color="#00F0FF", opacity=1)
                chart = _style_altair_chart((area + points).properties(height=300))
                st.altair_chart(chart, use_container_width=True)

    with col_fmt:
        with st.container(border=True):
            st.markdown("#### 🪪 Single-Line vs Double-Line")
            fmt_df = stats["plate_format_df"]
            if fmt_df.empty:
                st.info("No plate format data yet.")
            else:
                donut = (
                    alt.Chart(fmt_df)
                    .mark_arc(innerRadius=62, outerRadius=105, cornerRadius=6)
                    .encode(
                        theta=alt.Theta("count:Q"),
                        color=alt.Color(
                            "plate_format:N",
                            title="Plate Format",
                            scale=alt.Scale(
                                domain=["Single Line", "Double Line"],
                                range=["#00F0FF", "#7C3AED"],
                            ),
                        ),
                        tooltip=[
                            alt.Tooltip("plate_format:N", title="Format"),
                            alt.Tooltip("count:Q", title="Vehicles"),
                        ],
                    )
                    .properties(height=300)
                )
                st.altair_chart(_style_altair_chart(donut), use_container_width=True)

    # Row 2: State-wise Distribution
    with st.container(border=True):
        st.markdown("#### 🗺️ State-Wise Vehicle Distribution")
        state_df = stats["state_distribution_df"]
        if state_df.empty:
            st.info("No valid Indian state codes have been identified in saved detections yet.")
        else:
            bars = (
                alt.Chart(state_df)
                .mark_bar(cornerRadiusTopRight=8, cornerRadiusBottomRight=8)
                .encode(
                    x=alt.X("count:Q", title="Detected Vehicles", axis=alt.Axis(tickMinStep=1)),
                    y=alt.Y("state:N", sort="-x", title="State / Union Territory"),
                    color=alt.Color(
                        "count:Q",
                        legend=None,
                        scale=alt.Scale(range=["#0077FF", "#00F0FF"]),
                    ),
                    tooltip=[
                        alt.Tooltip("state:N", title="State / UT"),
                        alt.Tooltip("count:Q", title="Detections"),
                    ],
                )
                .properties(height=max(220, min(460, len(state_df) * 34)))
            )
            st.altair_chart(_style_altair_chart(bars), use_container_width=True)

    # Row 3: Latest Detections Snapshot
    with st.container(border=True):
        st.markdown("#### 🕒 Recent Detections")
        recent_df = db.get_detections().head(6)
        if not recent_df.empty:
            display_cols = [
                "id",
                "registration_number",
                "state",
                "rto_code",
                "plate_format",
                "ocr_confidence",
                "detected_at",
            ]
            st.dataframe(
                recent_df[display_cols].rename(
                    columns={
                        "id": "ID",
                        "registration_number": "Registration Number",
                        "state": "State / UT",
                        "rto_code": "RTO",
                        "plate_format": "Format",
                        "ocr_confidence": "OCR Conf (%)",
                        "detected_at": "Timestamp",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )
