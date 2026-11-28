"""SQLite database operations for AUTO VISION ANPR."""

from __future__ import annotations

import os
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

import cv2
import numpy as np
import pandas as pd

from indian_plates import normalize_for_uniqueness, parse_indian_plate

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = BASE_DIR / "anpr_database.db"
DEFAULT_IMAGES_DIR = BASE_DIR / "saved_images"


class ANPRDatabase:
    """Manages SQLite persistence for vehicle detections and registered vehicles."""

    def __init__(
        self,
        db_path: str | Path = DEFAULT_DB_PATH,
        images_dir: str | Path = DEFAULT_IMAGES_DIR,
    ) -> None:
        self.db_path = Path(db_path)
        self.images_dir = Path(images_dir)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.images_dir.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS detections (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    registration_number TEXT NOT NULL,
                    canonical_reg TEXT NOT NULL,
                    raw_ocr_text TEXT DEFAULT '',
                    country TEXT NOT NULL DEFAULT 'Unknown',
                    state TEXT NOT NULL DEFAULT 'Unidentified',
                    state_code TEXT DEFAULT '',
                    rto_code TEXT DEFAULT '',
                    plate_format TEXT NOT NULL DEFAULT 'Single Line',
                    ocr_confidence REAL NOT NULL DEFAULT 0.0,
                    yolo_confidence REAL NOT NULL DEFAULT 0.0,
                    is_valid_plate INTEGER NOT NULL DEFAULT 0,
                    original_image_path TEXT DEFAULT '',
                    annotated_image_path TEXT DEFAULT '',
                    cropped_image_path TEXT DEFAULT '',
                    detected_at TEXT NOT NULL,
                    notes TEXT DEFAULT ''
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS vehicles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    registration_number TEXT NOT NULL,
                    canonical_reg TEXT NOT NULL UNIQUE,
                    owner_name TEXT NOT NULL DEFAULT '',
                    vehicle_type TEXT NOT NULL DEFAULT 'Car / SUV',
                    vehicle_make_model TEXT DEFAULT '',
                    color TEXT DEFAULT '',
                    country TEXT NOT NULL DEFAULT 'Unknown',
                    state TEXT NOT NULL DEFAULT 'Unidentified',
                    state_code TEXT DEFAULT '',
                    rto_code TEXT DEFAULT '',
                    plate_format TEXT NOT NULL DEFAULT 'Single Line',
                    status TEXT NOT NULL DEFAULT 'Active',
                    notes TEXT DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_detections_reg ON detections(canonical_reg)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_detections_date ON detections(detected_at)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_vehicles_reg ON vehicles(canonical_reg)"
            )

    def _save_rgb_image(self, rgb_image: Optional[np.ndarray], prefix: str) -> str:
        if rgb_image is None or rgb_image.size == 0:
            return ""
        filename = f"{prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}.png"
        out_path = self.images_dir / filename
        bgr = cv2.cvtColor(rgb_image, cv2.COLOR_RGB2BGR)
        cv2.imwrite(str(out_path), bgr)
        return str(out_path)

    def _safe_remove_file(self, path_str: str) -> None:
        if not path_str:
            return
        try:
            p = Path(path_str).resolve()
            if p.exists() and p.is_file() and self.images_dir.resolve() in p.parents:
                p.unlink()
        except OSError:
            pass

    # ------------------------------------------------------------------
    # Detections CRUD
    # ------------------------------------------------------------------
    def save_detection(
        self,
        registration_number: str,
        plate_format: str,
        ocr_confidence: float,
        yolo_confidence: float,
        raw_ocr_text: str = "",
        original_rgb: Optional[np.ndarray] = None,
        annotated_rgb: Optional[np.ndarray] = None,
        cropped_rgb: Optional[np.ndarray] = None,
        notes: str = "",
        detected_at: Optional[str] = None,
    ) -> int:
        """Persist a plate detection record and its associated images."""
        parsed = parse_indian_plate(registration_number, allow_ocr_repair=False)
        reg_display = parsed.normalized or registration_number.strip().upper()
        if not reg_display:
            raise ValueError("Registration number cannot be empty.")

        canonical = normalize_for_uniqueness(reg_display)
        timestamp = detected_at or datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        orig_path = self._save_rgb_image(original_rgb, "orig")
        ann_path = self._save_rgb_image(annotated_rgb, "bbox")
        crop_path = self._save_rgb_image(cropped_rgb, "crop")

        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO detections (
                    registration_number, canonical_reg, raw_ocr_text,
                    country, state, state_code, rto_code, plate_format,
                    ocr_confidence, yolo_confidence, is_valid_plate,
                    original_image_path, annotated_image_path, cropped_image_path,
                    detected_at, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    reg_display,
                    canonical,
                    raw_ocr_text,
                    parsed.country,
                    parsed.state,
                    parsed.state_code,
                    parsed.rto_code,
                    plate_format,
                    round(float(ocr_confidence), 2),
                    round(float(yolo_confidence), 2),
                    1 if parsed.is_valid else 0,
                    orig_path,
                    ann_path,
                    crop_path,
                    timestamp,
                    notes.strip(),
                ),
            )
            return int(cur.lastrowid)

    def get_detections(
        self,
        search: str = "",
        state: str = "All",
        plate_format: str = "All",
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
    ) -> pd.DataFrame:
        """Query detection history with optional search and filters."""
        query = "SELECT * FROM detections WHERE 1=1"
        params: List[Any] = []

        if search and search.strip():
            term = search.strip().upper()
            compact_term = "".join(ch for ch in term if ch.isalnum())
            query += " AND (UPPER(registration_number) LIKE ? OR canonical_reg LIKE ?)"
            params.extend([f"%{term}%", f"%{compact_term}%"])

        if state and state != "All":
            query += " AND state = ?"
            params.append(state)

        if plate_format and plate_format != "All":
            query += " AND plate_format = ?"
            params.append(plate_format)

        if date_from:
            query += " AND substr(detected_at, 1, 10) >= ?"
            params.append(str(date_from))

        if date_to:
            query += " AND substr(detected_at, 1, 10) <= ?"
            params.append(str(date_to))

        query += " ORDER BY detected_at DESC, id DESC"

        with self._connect() as conn:
            return pd.read_sql_query(query, conn, params=params)

    def get_detection_by_id(self, detection_id: int) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM detections WHERE id = ?", (int(detection_id),)
            ).fetchone()
            return dict(row) if row else None

    def get_distinct_detection_states(self) -> List[str]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT DISTINCT state FROM detections WHERE state != '' ORDER BY state ASC"
            ).fetchall()
            return [r["state"] for r in rows]

    def delete_detection(self, detection_id: int) -> bool:
        record = self.get_detection_by_id(detection_id)
        if not record:
            return False
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM detections WHERE id = ?", (int(detection_id),))
            deleted = cur.rowcount > 0
        if deleted:
            for col in ("original_image_path", "annotated_image_path", "cropped_image_path"):
                self._safe_remove_file(record.get(col, ""))
        return deleted

    def clear_detections(self) -> int:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT original_image_path, annotated_image_path, cropped_image_path FROM detections"
            ).fetchall()
            cur = conn.execute("DELETE FROM detections")
            count = cur.rowcount
        for row in rows:
            for col in ("original_image_path", "annotated_image_path", "cropped_image_path"):
                self._safe_remove_file(row[col])
        return int(count)

    # ------------------------------------------------------------------
    # Dashboard Analytics
    # ------------------------------------------------------------------
    def get_dashboard_stats(self) -> Dict[str, Any]:
        today_str = datetime.now().strftime("%Y-%m-%d")
        with self._connect() as conn:
            total_detections = conn.execute("SELECT COUNT(*) FROM detections").fetchone()[0]
            today_detections = conn.execute(
                "SELECT COUNT(*) FROM detections WHERE substr(detected_at, 1, 10) = ?",
                (today_str,),
            ).fetchone()[0]
            single_line_count = conn.execute(
                "SELECT COUNT(*) FROM detections WHERE plate_format = 'Single Line'"
            ).fetchone()[0]
            double_line_count = conn.execute(
                "SELECT COUNT(*) FROM detections WHERE plate_format = 'Double Line'"
            ).fetchone()[0]
            registered_states_count = conn.execute(
                """
                SELECT COUNT(DISTINCT state) FROM detections
                WHERE state IS NOT NULL AND state != '' AND state != 'Unidentified'
                """
            ).fetchone()[0]
            registered_vehicles_count = conn.execute(
                "SELECT COUNT(*) FROM vehicles"
            ).fetchone()[0]

            daily_df = pd.read_sql_query(
                """
                SELECT substr(detected_at, 1, 10) AS date, COUNT(*) AS detections
                FROM detections
                GROUP BY substr(detected_at, 1, 10)
                ORDER BY date ASC
                """,
                conn,
            )
            state_df = pd.read_sql_query(
                """
                SELECT state, COUNT(*) AS count
                FROM detections
                WHERE state IS NOT NULL AND state != '' AND state != 'Unidentified'
                GROUP BY state
                ORDER BY count DESC
                """,
                conn,
            )
            format_df = pd.read_sql_query(
                """
                SELECT plate_format, COUNT(*) AS count
                FROM detections
                GROUP BY plate_format
                ORDER BY count DESC
                """,
                conn,
            )

        return {
            "total_detections": int(total_detections),
            "today_detections": int(today_detections),
            "single_line_count": int(single_line_count),
            "double_line_count": int(double_line_count),
            "registered_states_count": int(registered_states_count),
            "registered_vehicles_count": int(registered_vehicles_count),
            "daily_activity_df": daily_df,
            "state_distribution_df": state_df,
            "plate_format_df": format_df,
        }

    # ------------------------------------------------------------------
    # Vehicles Registry CRUD
    # ------------------------------------------------------------------
    def add_vehicle(
        self,
        registration_number: str,
        owner_name: str,
        vehicle_type: str = "Car / SUV",
        vehicle_make_model: str = "",
        color: str = "",
        plate_format: str = "Single Line",
        status: str = "Active",
        notes: str = "",
    ) -> int:
        parsed = parse_indian_plate(registration_number, allow_ocr_repair=False)
        reg_display = parsed.normalized or registration_number.strip().upper()
        canonical = normalize_for_uniqueness(reg_display)
        if not canonical:
            raise ValueError("Registration number is required.")

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._connect() as conn:
            existing = conn.execute(
                "SELECT id FROM vehicles WHERE canonical_reg = ?", (canonical,)
            ).fetchone()
            if existing:
                raise ValueError(
                    f"Vehicle with registration '{reg_display}' is already registered."
                )
            cur = conn.execute(
                """
                INSERT INTO vehicles (
                    registration_number, canonical_reg, owner_name, vehicle_type,
                    vehicle_make_model, color, country, state, state_code, rto_code,
                    plate_format, status, notes, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    reg_display,
                    canonical,
                    owner_name.strip(),
                    vehicle_type,
                    vehicle_make_model.strip(),
                    color.strip(),
                    parsed.country,
                    parsed.state,
                    parsed.state_code,
                    parsed.rto_code,
                    plate_format,
                    status,
                    notes.strip(),
                    now_str,
                    now_str,
                ),
            )
            return int(cur.lastrowid)

    def update_vehicle(
        self,
        vehicle_id: int,
        registration_number: str,
        owner_name: str,
        vehicle_type: str,
        vehicle_make_model: str,
        color: str,
        plate_format: str,
        status: str,
        notes: str = "",
    ) -> bool:
        parsed = parse_indian_plate(registration_number, allow_ocr_repair=False)
        reg_display = parsed.normalized or registration_number.strip().upper()
        canonical = normalize_for_uniqueness(reg_display)
        if not canonical:
            raise ValueError("Registration number is required.")

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._connect() as conn:
            collision = conn.execute(
                "SELECT id FROM vehicles WHERE canonical_reg = ? AND id != ?",
                (canonical, int(vehicle_id)),
            ).fetchone()
            if collision:
                raise ValueError(
                    f"Another vehicle with registration '{reg_display}' already exists."
                )
            cur = conn.execute(
                """
                UPDATE vehicles SET
                    registration_number = ?,
                    canonical_reg = ?,
                    owner_name = ?,
                    vehicle_type = ?,
                    vehicle_make_model = ?,
                    color = ?,
                    country = ?,
                    state = ?,
                    state_code = ?,
                    rto_code = ?,
                    plate_format = ?,
                    status = ?,
                    notes = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    reg_display,
                    canonical,
                    owner_name.strip(),
                    vehicle_type,
                    vehicle_make_model.strip(),
                    color.strip(),
                    parsed.country,
                    parsed.state,
                    parsed.state_code,
                    parsed.rto_code,
                    plate_format,
                    status,
                    notes.strip(),
                    now_str,
                    int(vehicle_id),
                ),
            )
            return cur.rowcount > 0

    def delete_vehicle(self, vehicle_id: int) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM vehicles WHERE id = ?", (int(vehicle_id),))
            return cur.rowcount > 0

    def get_vehicles(
        self,
        search: str = "",
        state: str = "All",
        vehicle_type: str = "All",
        status: str = "All",
    ) -> pd.DataFrame:
        query = "SELECT * FROM vehicles WHERE 1=1"
        params: List[Any] = []

        if search and search.strip():
            term = search.strip().upper()
            compact_term = "".join(ch for ch in term if ch.isalnum())
            query += (
                " AND (UPPER(registration_number) LIKE ? OR canonical_reg LIKE ? "
                "OR UPPER(owner_name) LIKE ? OR UPPER(vehicle_make_model) LIKE ?)"
            )
            params.extend([f"%{term}%", f"%{compact_term}%", f"%{term}%", f"%{term}%"])

        if state and state != "All":
            query += " AND state = ?"
            params.append(state)

        if vehicle_type and vehicle_type != "All":
            query += " AND vehicle_type = ?"
            params.append(vehicle_type)

        if status and status != "All":
            query += " AND status = ?"
            params.append(status)

        query += " ORDER BY updated_at DESC, id DESC"
        with self._connect() as conn:
            return pd.read_sql_query(query, conn, params=params)

    def get_distinct_vehicle_states(self) -> List[str]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT DISTINCT state FROM vehicles WHERE state != '' ORDER BY state ASC"
            ).fetchall()
            return [r["state"] for r in rows]

    def find_vehicle_by_registration(self, registration_number: str) -> Optional[Dict[str, Any]]:
        canonical = normalize_for_uniqueness(registration_number)
        if not canonical:
            return None
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM vehicles WHERE canonical_reg = ?", (canonical,)
            ).fetchone()
            return dict(row) if row else None
