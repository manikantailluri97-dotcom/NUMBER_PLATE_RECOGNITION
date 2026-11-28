"""Automated unit and integration tests for AUTO VISION ANPR."""

from __future__ import annotations

import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import cv2
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database import ANPRDatabase
from detector import assemble_ocr_lines, extract_plate_text
from exporter import dataframe_to_csv_bytes, dataframe_to_excel_bytes
from indian_plates import normalize_for_uniqueness, parse_indian_plate


class TestIndianPlates(unittest.TestCase):
    def test_valid_standard_plates(self) -> None:
        cases = [
            ("AP 05 AB 1234", "AP", "Andhra Pradesh", "05", "AP 05 AB 1234"),
            ("TS09CD5678", "TS", "Telangana", "09", "TS 09 CD 5678"),
            ("ka 03 mn 1234", "KA", "Karnataka", "03", "KA 03 MN 1234"),
            ("TN-10-XY-9876", "TN", "Tamil Nadu", "10", "TN 10 XY 9876"),
            ("MH 12 AB 4567", "MH", "Maharashtra", "12", "MH 12 AB 4567"),
            ("KL 07 CQ 0001", "KL", "Kerala", "07", "KL 07 CQ 0001"),
            ("DL 01 C 4321", "DL", "Delhi", "01", "DL 01 C 4321"),
        ]
        for raw, exp_code, exp_state, exp_rto, exp_norm in cases:
            parsed = parse_indian_plate(raw)
            self.assertTrue(parsed.is_valid, f"Expected valid for {raw}")
            self.assertEqual(parsed.country, "India")
            self.assertEqual(parsed.state_code, exp_code)
            self.assertEqual(parsed.state, exp_state)
            self.assertEqual(parsed.rto_code, exp_rto)
            self.assertEqual(parsed.normalized, exp_norm)

    def test_invalid_plate_never_identifies_state(self) -> None:
        for invalid in ["XX 05 AB 1234", "ZZ12CD9999", "HELLO", "123456"]:
            parsed = parse_indian_plate(invalid, allow_ocr_repair=True)
            self.assertFalse(parsed.is_valid, f"Expected invalid for {invalid}")
            self.assertEqual(parsed.state, "Unidentified")
            self.assertEqual(parsed.state_code, "")
            self.assertEqual(parsed.rto_code, "")
            self.assertEqual(parsed.country, "Unknown")

    def test_hsrp_ind_prefix_stripping(self) -> None:
        parsed = parse_indian_plate("IND AP 05 AB 1234")
        self.assertTrue(parsed.is_valid)
        self.assertEqual(parsed.normalized, "AP 05 AB 1234")
        self.assertEqual(parsed.state, "Andhra Pradesh")


class TestDatabaseAndExporter(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        tmp_path = Path(self._tmp.name)
        self.db = ANPRDatabase(
            db_path=tmp_path / "test_anpr.db",
            images_dir=tmp_path / "saved_images",
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_detection_crud_filters_and_stats(self) -> None:
        dummy_img = np.full((60, 180, 3), 240, dtype=np.uint8)
        id1 = self.db.save_detection(
            registration_number="AP 05 AB 1234",
            plate_format="Single Line",
            ocr_confidence=92.5,
            yolo_confidence=88.0,
            raw_ocr_text="AP05AB1234",
            original_rgb=dummy_img,
            annotated_rgb=dummy_img,
            cropped_rgb=dummy_img,
            notes="Gate A",
        )
        id2 = self.db.save_detection(
            registration_number="TS 09 CD 5678",
            plate_format="Double Line",
            ocr_confidence=86.0,
            yolo_confidence=91.2,
            raw_ocr_text="TS09 CD5678",
            original_rgb=dummy_img,
            annotated_rgb=dummy_img,
            cropped_rgb=dummy_img,
        )
        self.assertGreater(id2, id1)

        stats = self.db.get_dashboard_stats()
        self.assertEqual(stats["total_detections"], 2)
        self.assertEqual(stats["today_detections"], 2)
        self.assertEqual(stats["single_line_count"], 1)
        self.assertEqual(stats["double_line_count"], 1)
        self.assertEqual(stats["registered_states_count"], 2)

        # Filters
        df_search = self.db.get_detections(search="ap05")
        self.assertEqual(len(df_search), 1)
        self.assertEqual(df_search.iloc[0]["state"], "Andhra Pradesh")

        df_fmt = self.db.get_detections(plate_format="Double Line")
        self.assertEqual(len(df_fmt), 1)
        self.assertEqual(df_fmt.iloc[0]["registration_number"], "TS 09 CD 5678")

        # Export CSV and valid XLSX
        csv_bytes = dataframe_to_csv_bytes(df_search)
        self.assertIn(b"AP 05 AB 1234", csv_bytes)

        xlsx_bytes = dataframe_to_excel_bytes(self.db.get_detections())
        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tf:
            tf.write(xlsx_bytes)
            xlsx_path = Path(tf.name)
        try:
            with zipfile.ZipFile(xlsx_path, "r") as zf:
                names = set(zf.namelist())
                self.assertIn("xl/worksheets/sheet1.xml", names)
                root = ET.fromstring(zf.read("xl/worksheets/sheet1.xml"))
                xml_text = ET.tostring(root, encoding="unicode")
                self.assertIn("AP 05 AB 1234", xml_text)
                self.assertIn("TS 09 CD 5678", xml_text)
        finally:
            xlsx_path.unlink(missing_ok=True)

        # Delete single record & verify image cleanup
        rec1 = self.db.get_detection_by_id(id1)
        self.assertIsNotNone(rec1)
        orig_path = Path(rec1["original_image_path"])
        self.assertTrue(orig_path.exists())
        self.assertTrue(self.db.delete_detection(id1))
        self.assertFalse(orig_path.exists())
        self.assertEqual(self.db.get_dashboard_stats()["total_detections"], 1)

        # Clear history
        cleared = self.db.clear_detections()
        self.assertEqual(cleared, 1)
        self.assertEqual(self.db.get_dashboard_stats()["total_detections"], 0)

    def test_vehicles_crud_and_duplicate_prevention(self) -> None:
        vid = self.db.add_vehicle(
            registration_number="KA 03 MN 1234",
            owner_name="Priya Nair",
            vehicle_type="Car / SUV",
            vehicle_make_model="Tata Nexon",
            color="Blue",
            plate_format="Single Line",
            status="Active",
        )
        self.assertGreater(vid, 0)

        # Duplicate with different spacing/casing must fail
        with self.assertRaises(ValueError):
            self.db.add_vehicle(
                registration_number="ka03mn1234",
                owner_name="Duplicate Owner",
            )

        found = self.db.find_vehicle_by_registration("KA03MN1234")
        self.assertIsNotNone(found)
        self.assertEqual(found["state"], "Karnataka")
        self.assertEqual(found["rto_code"], "03")

        # Update & delete
        self.assertTrue(
            self.db.update_vehicle(
                vehicle_id=vid,
                registration_number="MH 12 AB 4567",
                owner_name="Priya Nair",
                vehicle_type="Car / SUV",
                vehicle_make_model="Tata Nexon EV",
                color="Cyan",
                plate_format="Single Line",
                status="VIP / Whitelisted",
            )
        )
        updated = self.db.find_vehicle_by_registration("MH 12 AB 4567")
        self.assertIsNotNone(updated)
        self.assertEqual(updated["state"], "Maharashtra")
        self.assertTrue(self.db.delete_vehicle(vid))
        self.assertEqual(len(self.db.get_vehicles()), 0)
        self.assertEqual(normalize_for_uniqueness("ap 05 ab 1234"), "AP05AB1234")


class TestOCRLineClustering(unittest.TestCase):
    def test_double_line_clustering_and_ind_filter(self) -> None:
        # Simulate EasyOCR boxes: IND hologram + 2 stacked rows (AP 05 / AB 1234)
        fake_boxes = [
            ([[8, 35], [32, 35], [32, 65], [8, 65]], "IND", 0.90),
            ([[110, 58], [210, 58], [210, 95], [110, 95]], "1234", 0.96),
            ([[45, 12], [110, 12], [110, 48], [45, 48]], "AP", 0.94),
            ([[45, 58], [105, 58], [105, 95], [45, 95]], "AB", 0.95),
            ([[115, 12], [175, 12], [175, 48], [115, 48]], "05", 0.93),
        ]
        combined, conf, line_count = assemble_ocr_lines(fake_boxes, img_w=240, img_h=110)
        self.assertEqual(line_count, 2)
        self.assertEqual(combined, "AP 05 AB 1234")
        self.assertGreater(conf, 90.0)

    def test_extract_plate_text_single_and_double_line(self) -> None:
        class _FakeReader:
            def __init__(self, mode: str) -> None:
                self.mode = mode

            def readtext(self, img, detail=1, paragraph=False, allowlist=None):
                if self.mode == "single":
                    return [
                        ([[10, 20], [50, 20], [50, 80], [10, 80]], "IND", 0.91),
                        ([[60, 15], [390, 15], [390, 95], [60, 95]], "MH 12 AB 4567", 0.94),
                    ]
                # Double line: stacked TS 09 / CD 5678
                return [
                    ([[30, 12], [170, 12], [170, 62], [30, 62]], "TS 09", 0.92),
                    ([[25, 78], [195, 78], [195, 130], [25, 130]], "CD 5678", 0.95),
                ]

        single_img = np.full((110, 420, 3), 245, dtype=np.uint8)
        raw, formatted, conf, fmt, parsed = extract_plate_text(
            single_img, reader=_FakeReader("single")
        )
        self.assertTrue(parsed.is_valid)
        self.assertEqual(formatted, "MH 12 AB 4567")
        self.assertEqual(parsed.state, "Maharashtra")
        self.assertEqual(parsed.rto_code, "12")
        self.assertEqual(fmt, "Single Line")
        self.assertGreater(conf, 90.0)

        double_img = np.full((150, 220, 3), 245, dtype=np.uint8)
        raw2, formatted2, conf2, fmt2, parsed2 = extract_plate_text(
            double_img, reader=_FakeReader("double")
        )
        self.assertTrue(parsed2.is_valid)
        self.assertEqual(formatted2, "TS 09 CD 5678")
        self.assertEqual(parsed2.state, "Telangana")
        self.assertEqual(parsed2.rto_code, "09")
        self.assertEqual(fmt2, "Double Line")
        self.assertGreater(conf2, 90.0)


class TestUIModulesImport(unittest.TestCase):
    def test_all_ui_modules_and_app_import_cleanly(self) -> None:
        import app
        import styles
        from ui import about, dashboard, history, home, recognize, vehicles

        self.assertTrue(callable(app.main))
        self.assertTrue(callable(styles.inject_theme))
        for mod in (home, dashboard, recognize, history, vehicles, about):
            self.assertIsNotNone(mod)


if __name__ == "__main__":
    unittest.main()
