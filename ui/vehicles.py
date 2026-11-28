"""Manage Vehicles Registry Page for AUTO VISION ANPR."""

from __future__ import annotations

import streamlit as st

from database import ANPRDatabase
from indian_plates import parse_indian_plate
from styles import render_kpi_card, render_page_header

VEHICLE_TYPES = [
    "Car / SUV",
    "Two-Wheeler",
    "Auto-Rickshaw",
    "Commercial / Truck",
    "Bus",
    "EV / Other",
]
VEHICLE_STATUSES = ["Active", "VIP / Whitelisted", "Watchlist", "Suspended"]


def render_vehicles(db: ANPRDatabase) -> None:
    """Render vehicle registry CRUD with search, filtering, and duplicate prevention."""
    render_page_header(
        "Manage Vehicles Registry",
        "Add, edit, search, filter, and manage registered vehicles with duplicate registration protection.",
        badge="FLEET & ACCESS REGISTRY",
    )

    all_df = db.get_vehicles()
    active_cnt = int((all_df["status"] == "Active").sum()) if not all_df.empty else 0
    vip_cnt = int((all_df["status"] == "VIP / Whitelisted").sum()) if not all_df.empty else 0
    watch_cnt = int((all_df["status"] == "Watchlist").sum()) if not all_df.empty else 0

    k1, k2, k3, k4 = st.columns(4, gap="medium")
    with k1:
        render_kpi_card("Registered Vehicles", f"{len(all_df):,}", "Unique plates in registry", "🚘")
    with k2:
        render_kpi_card("Active", f"{active_cnt:,}", "Cleared vehicles", "✅")
    with k3:
        render_kpi_card("VIP / Whitelisted", f"{vip_cnt:,}", "Priority access", "⭐")
    with k4:
        render_kpi_card("Watchlist", f"{watch_cnt:,}", "Flagged entries", "🚨")

    st.markdown("<div style='height:1rem;'></div>", unsafe_allow_html=True)

    tab_list, tab_add = st.tabs(["📋 Vehicle Directory & Edit", "➕ Add New Vehicle"])

    with tab_add:
        with st.container(border=True):
            st.markdown("#### Register a New Vehicle")
            with st.form("add_vehicle_form", clear_on_submit=True):
                c1, c2, c3 = st.columns(3, gap="medium")
                with c1:
                    new_reg = st.text_input(
                        "Registration Number *",
                        placeholder="e.g., AP 05 AB 1234",
                    )
                    new_owner = st.text_input("Owner Name *", placeholder="e.g., Arjun Rao")
                with c2:
                    new_type = st.selectbox("Vehicle Type", options=VEHICLE_TYPES)
                    new_make = st.text_input("Make / Model", placeholder="e.g., Hyundai Creta")
                with c3:
                    new_color = st.text_input("Color", placeholder="e.g., Midnight Blue")
                    new_fmt = st.selectbox("Plate Format", options=["Single Line", "Double Line"])

                c4, c5 = st.columns([1, 2], gap="medium")
                with c4:
                    new_status = st.selectbox("Status", options=VEHICLE_STATUSES)
                with c5:
                    new_notes = st.text_input("Notes (optional)", placeholder="Department, pass ID, remarks...")

                submitted = st.form_submit_button("➕ Add Vehicle Record", use_container_width=True)
                if submitted:
                    if not new_reg.strip() or not new_owner.strip():
                        st.error("Registration Number and Owner Name are required.")
                    else:
                        try:
                            vid = db.add_vehicle(
                                registration_number=new_reg,
                                owner_name=new_owner,
                                vehicle_type=new_type,
                                vehicle_make_model=new_make,
                                color=new_color,
                                plate_format=new_fmt,
                                status=new_status,
                                notes=new_notes,
                            )
                            parsed = parse_indian_plate(new_reg, allow_ocr_repair=False)
                            st.success(
                                f"Vehicle **#{vid}** ({parsed.normalized or new_reg.upper()}) registered! "
                                f"State: **{parsed.state}** | RTO: **{parsed.rto_code or '—'}**"
                            )
                            st.rerun()
                        except ValueError as exc:
                            st.error(str(exc))

    with tab_list:
        states = ["All"] + db.get_distinct_vehicle_states()
        with st.container(border=True):
            s1, s2, s3, s4 = st.columns([1.4, 1.0, 1.0, 0.9], gap="medium")
            with s1:
                v_search = st.text_input(
                    "🔍 Search Reg / Owner / Model",
                    placeholder="Search plate, owner, or make...",
                    key="veh_search",
                )
            with s2:
                v_state = st.selectbox("Filter by State", options=states, key="veh_state")
            with s3:
                v_type = st.selectbox("Filter by Type", options=["All"] + VEHICLE_TYPES, key="veh_type")
            with s4:
                v_status = st.selectbox("Filter by Status", options=["All"] + VEHICLE_STATUSES, key="veh_status")

        veh_df = db.get_vehicles(
            search=v_search,
            state=v_state,
            vehicle_type=v_type,
            status=v_status,
        )

        if veh_df.empty:
            st.info("No vehicles found matching the selected filters.")
            return

        display_cols = [
            "id",
            "registration_number",
            "owner_name",
            "vehicle_type",
            "vehicle_make_model",
            "state",
            "rto_code",
            "plate_format",
            "status",
            "updated_at",
        ]
        st.dataframe(
            veh_df[display_cols].rename(
                columns={
                    "id": "ID",
                    "registration_number": "Registration Number",
                    "owner_name": "Owner",
                    "vehicle_type": "Type",
                    "vehicle_make_model": "Make / Model",
                    "state": "State / UT",
                    "rto_code": "RTO",
                    "plate_format": "Plate Format",
                    "status": "Status",
                    "updated_at": "Updated At",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )

        # Edit / Delete Selected Vehicle
        st.markdown("### ✏️ Edit or Delete Vehicle")
        veh_records = veh_df.to_dict(orient="records")
        chosen = st.selectbox(
            "Select vehicle record:",
            options=veh_records,
            format_func=lambda r: f"#{r['id']} | {r['registration_number']} — {r['owner_name']} ({r['status']})",
            key="veh_select_edit",
        )

        if chosen:
            with st.container(border=True):
                with st.form(f"edit_veh_form_{chosen['id']}"):
                    ec1, ec2, ec3 = st.columns(3, gap="medium")
                    with ec1:
                        ed_reg = st.text_input("Registration Number *", value=chosen["registration_number"])
                        ed_owner = st.text_input("Owner Name *", value=chosen["owner_name"])
                    with ec2:
                        type_idx = VEHICLE_TYPES.index(chosen["vehicle_type"]) if chosen["vehicle_type"] in VEHICLE_TYPES else 0
                        ed_type = st.selectbox("Vehicle Type", options=VEHICLE_TYPES, index=type_idx)
                        ed_make = st.text_input("Make / Model", value=chosen.get("vehicle_make_model", ""))
                    with ec3:
                        ed_color = st.text_input("Color", value=chosen.get("color", ""))
                        fmt_idx = 0 if chosen.get("plate_format") == "Single Line" else 1
                        ed_fmt = st.selectbox("Plate Format", options=["Single Line", "Double Line"], index=fmt_idx)

                    ec4, ec5 = st.columns([1, 2], gap="medium")
                    with ec4:
                        st_idx = VEHICLE_STATUSES.index(chosen["status"]) if chosen["status"] in VEHICLE_STATUSES else 0
                        ed_status = st.selectbox("Status", options=VEHICLE_STATUSES, index=st_idx)
                    with ec5:
                        ed_notes = st.text_input("Notes", value=chosen.get("notes", ""))

                    b1, b2 = st.columns(2, gap="medium")
                    with b1:
                        save_changes = st.form_submit_button("💾 Save Changes", use_container_width=True)
                    with b2:
                        delete_veh = st.form_submit_button("🗑️ Delete Vehicle", use_container_width=True)

                    if save_changes:
                        if not ed_reg.strip() or not ed_owner.strip():
                            st.error("Registration Number and Owner Name are required.")
                        else:
                            try:
                                db.update_vehicle(
                                    vehicle_id=int(chosen["id"]),
                                    registration_number=ed_reg,
                                    owner_name=ed_owner,
                                    vehicle_type=ed_type,
                                    vehicle_make_model=ed_make,
                                    color=ed_color,
                                    plate_format=ed_fmt,
                                    status=ed_status,
                                    notes=ed_notes,
                                )
                                st.success(f"Updated vehicle #{chosen['id']}.")
                                st.rerun()
                            except ValueError as exc:
                                st.error(str(exc))

                    if delete_veh:
                        db.delete_vehicle(int(chosen["id"]))
                        st.success(f"Deleted vehicle #{chosen['id']}.")
                        st.rerun()
