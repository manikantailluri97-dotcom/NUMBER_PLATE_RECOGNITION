"""YOLO license plate detection and EasyOCR recognition pipeline for Indian plates."""

from __future__ import annotations

import re
import statistics
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

from indian_plates import ParsedIndianPlate, clean_alphanumeric, parse_indian_plate

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_MODEL_PATH = BASE_DIR / "models" / "best.pt"

_YOLO_CACHE: Dict[str, object] = {}
_OCR_READER = None


@dataclass
class PlateCandidate:
    """Represents one detected & OCR-processed vehicle number plate."""

    plate_index: int
    bbox: Tuple[int, int, int, int]
    yolo_confidence: float
    ocr_confidence: float
    raw_ocr_text: str
    recognized_text: str
    plate_format: str
    parsed: ParsedIndianPlate
    cropped_rgb: np.ndarray


@dataclass
class DetectionPipelineResult:
    """Full output of running ANPR on an input vehicle image."""

    original_rgb: np.ndarray
    annotated_rgb: np.ndarray
    plates: List[PlateCandidate]
    model_path: str


def get_model_status(model_path: str | Path = DEFAULT_MODEL_PATH) -> Dict[str, object]:
    """Check whether the trained YOLO weights file exists on disk."""
    p = Path(model_path)
    exists = p.exists() and p.is_file()
    size_mb = round(p.stat().st_size / (1024 * 1024), 2) if exists else 0.0
    return {
        "exists": exists,
        "path": str(p),
        "size_mb": size_mb,
    }


def load_yolo_model(model_path: str | Path = DEFAULT_MODEL_PATH):
    """Load and cache the Ultralytics YOLO model."""
    p = Path(model_path)
    if not p.exists():
        raise FileNotFoundError(
            f"YOLO model weights not found at '{p}'. Please place your trained best.pt file there."
        )
    key = str(p.resolve())
    if key not in _YOLO_CACHE:
        from ultralytics import YOLO

        _YOLO_CACHE[key] = YOLO(key)
    return _YOLO_CACHE[key]


def load_ocr_reader():
    """Lazily initialize and cache the EasyOCR English reader."""
    global _OCR_READER
    if _OCR_READER is None:
        import easyocr
        import torch

        use_gpu = torch.cuda.is_available()
        try:
            _OCR_READER = easyocr.Reader(["en"], gpu=use_gpu, verbose=False)
        except PermissionError:
            cache_dir = BASE_DIR / ".easyocr_cache"
            cache_dir.mkdir(parents=True, exist_ok=True)
            _OCR_READER = easyocr.Reader(
                ["en"],
                gpu=use_gpu,
                verbose=False,
                model_storage_directory=str(cache_dir),
                user_network_directory=str(cache_dir),
            )
    return _OCR_READER


def _upscale_plate(plate_rgb: np.ndarray, target_min_height: int = 150) -> np.ndarray:
    h, w = plate_rgb.shape[:2]
    if h <= 0 or w <= 0:
        return plate_rgb
    if h >= target_min_height:
        return plate_rgb
    scale = min(4.0, target_min_height / float(h))
    new_w = max(1, int(round(w * scale)))
    new_h = max(1, int(round(h * scale)))
    return cv2.resize(plate_rgb, (new_w, new_h), interpolation=cv2.INTER_CUBIC)


def _enhance_plate_clahe(plate_rgb: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(plate_rgb, cv2.COLOR_RGB2GRAY)
    denoised = cv2.bilateralFilter(gray, d=7, sigmaColor=50, sigmaSpace=50)
    clahe = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(8, 8))
    enhanced = clahe.apply(denoised)
    sharpen_kernel = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]], dtype=np.float32)
    sharpened = cv2.filter2D(enhanced, -1, sharpen_kernel)
    return cv2.cvtColor(sharpened, cv2.COLOR_GRAY2RGB)


def _enhance_plate_threshold(plate_rgb: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(plate_rgb, cv2.COLOR_RGB2GRAY)
    blur = cv2.GaussianBlur(gray, (3, 3), 0)
    thresh = cv2.adaptiveThreshold(
        blur, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 25, 9
    )
    return cv2.cvtColor(thresh, cv2.COLOR_GRAY2RGB)


def _is_hsrp_ind_badge(text: str, x_center: float, img_w: int, box_h: float, median_h: float) -> bool:
    """Filter out the small blue/black 'IND' sticker on the left of Indian HSRP plates."""
    alnum = re.sub(r"[^A-Z0-9]", "", text.upper())
    if alnum in {"IND", "1ND", "INO"} and x_center < 0.25 * max(img_w, 1):
        return True
    if alnum == "IND" and box_h < 0.72 * max(median_h, 1):
        return True
    return False


def assemble_ocr_lines(
    ocr_results: List[tuple],
    img_w: int,
    img_h: int,
) -> Tuple[str, float, int]:
    """
    Group EasyOCR bounding boxes into top-to-bottom horizontal lines and
    sort left-to-right within each line. Handles both single-line and double-line plates.

    Returns (combined_text, mean_confidence_pct, line_count).
    """
    items = []
    heights = []
    for entry in ocr_results:
        if len(entry) < 3:
            continue
        bbox, text, conf = entry[0], str(entry[1]), float(entry[2])
        cleaned = re.sub(r"[^A-Z0-9\s]", "", text.upper()).strip()
        if not cleaned or conf < 0.05:
            continue
        xs = [pt[0] for pt in bbox]
        ys = [pt[1] for pt in bbox]
        x_min, x_max = min(xs), max(xs)
        y_min, y_max = min(ys), max(ys)
        box_h = max(1.0, y_max - y_min)
        y_center = 0.5 * (y_min + y_max)
        x_center = 0.5 * (x_min + x_max)
        items.append(
            {
                "text": cleaned,
                "conf": conf,
                "x_min": x_min,
                "x_center": x_center,
                "y_center": y_center,
                "height": box_h,
            }
        )
        heights.append(box_h)

    if not items:
        return "", 0.0, 0

    median_h = statistics.median(heights)
    filtered = [
        it
        for it in items
        if not _is_hsrp_ind_badge(it["text"], it["x_center"], img_w, it["height"], median_h)
    ]
    if not filtered:
        filtered = items

    # Sort top-to-bottom, then cluster into lines using vertical center proximity
    filtered.sort(key=lambda d: d["y_center"])
    line_tol = max(12.0, 0.55 * median_h)

    lines: List[List[dict]] = []
    for item in filtered:
        placed = False
        for line in lines:
            avg_y = sum(x["y_center"] for x in line) / len(line)
            if abs(item["y_center"] - avg_y) <= line_tol:
                line.append(item)
                placed = True
                break
        if not placed:
            lines.append([item])

    # Sort lines vertically, and tokens within each line left-to-right
    lines.sort(key=lambda ln: sum(x["y_center"] for x in ln) / len(ln))
    line_texts: List[str] = []
    confs: List[float] = []
    for line in lines:
        line.sort(key=lambda d: d["x_min"])
        line_str = " ".join(tok["text"] for tok in line)
        line_texts.append(line_str)
        confs.extend(tok["conf"] for tok in line)

    combined = " ".join(line_texts).strip()
    mean_conf_pct = (sum(confs) / len(confs)) * 100.0 if confs else 0.0
    return combined, round(mean_conf_pct, 2), len(lines)


def _run_easyocr_on_image(reader, rgb_img: np.ndarray) -> List[tuple]:
    return reader.readtext(
        rgb_img,
        detail=1,
        paragraph=False,
        allowlist="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 ",
    )


def extract_plate_text(
    cropped_rgb: np.ndarray,
    reader=None,
    forced_format: Optional[str] = None,
) -> Tuple[str, str, float, str, ParsedIndianPlate]:
    """
    Run multi-pass EasyOCR with single-line & double-line geometry handling.

    Returns (raw_text, formatted_text, ocr_confidence_pct, plate_format, parsed_plate).
    """
    if reader is None:
        reader = load_ocr_reader()

    upscaled = _upscale_plate(cropped_rgb)
    h, w = upscaled.shape[:2]
    aspect_ratio = w / float(max(h, 1))

    variants: List[Tuple[str, np.ndarray]] = [
        ("upscaled", upscaled),
        ("clahe", _enhance_plate_clahe(upscaled)),
    ]

    best_score = (-1, -1, -1.0)
    best_result = None
    observed_line_counts: List[int] = []

    def _evaluate_candidate(raw_text: str, conf_pct: float, line_count: int) -> None:
        nonlocal best_score, best_result
        parsed = parse_indian_plate(raw_text, allow_ocr_repair=True)
        compact_len = len(clean_alphanumeric(raw_text))
        # Indian plates typically have 8-10 alphanumeric chars
        len_score = 1 if 8 <= compact_len <= 11 else 0
        valid_score = 1 if parsed.is_valid else 0
        score = (valid_score, len_score, conf_pct)
        if score > best_score:
            best_score = score
            best_result = (raw_text, parsed, conf_pct, line_count)

    for _, img_var in variants:
        res = _run_easyocr_on_image(reader, img_var)
        raw_text, conf_pct, line_cnt = assemble_ocr_lines(res, w, h)
        if line_cnt > 0:
            observed_line_counts.append(line_cnt)
        _evaluate_candidate(raw_text, conf_pct, line_cnt)
        # Early exit if we already got a valid Indian plate with strong confidence
        if best_score[0] == 1 and best_score[2] >= 75.0:
            break

    # Try thresholded variant if still invalid or low confidence
    if best_score[0] == 0 or best_score[2] < 55.0:
        thresh_img = _enhance_plate_threshold(upscaled)
        res = _run_easyocr_on_image(reader, thresh_img)
        raw_text, conf_pct, line_cnt = assemble_ocr_lines(res, w, h)
        if line_cnt > 0:
            observed_line_counts.append(line_cnt)
        _evaluate_candidate(raw_text, conf_pct, line_cnt)

    # Determine single-line vs double-line format
    max_lines = max(observed_line_counts) if observed_line_counts else 1
    is_double_geom = aspect_ratio < 2.25 or max_lines >= 2
    if forced_format in ("Single Line", "Double Line"):
        plate_format = forced_format
    else:
        plate_format = "Double Line" if is_double_geom else "Single Line"

    # Double-line split pass: helpful for stacked 2-wheeler / commercial plates
    if plate_format == "Double Line" and (best_score[0] == 0 or best_score[2] < 70.0) and h >= 40:
        top_end = int(round(h * 0.56))
        bot_start = int(round(h * 0.44))
        top_crop = upscaled[:top_end, :]
        bot_crop = upscaled[bot_start:, :]
        res_top = _run_easyocr_on_image(reader, top_crop)
        res_bot = _run_easyocr_on_image(reader, bot_crop)
        top_txt, top_conf, _ = assemble_ocr_lines(res_top, w, top_crop.shape[0])
        bot_txt, bot_conf, _ = assemble_ocr_lines(res_bot, w, bot_crop.shape[0])
        combined_split = f"{top_txt} {bot_txt}".strip()
        confs = [c for c in (top_conf, bot_conf) if c > 0]
        split_conf = round(sum(confs) / len(confs), 2) if confs else 0.0
        _evaluate_candidate(combined_split, split_conf, 2)

    if best_result is None:
        empty_parsed = parse_indian_plate("", allow_ocr_repair=False)
        return "", "", 0.0, plate_format, empty_parsed

    raw_text, parsed, conf_pct, _ = best_result
    formatted = parsed.normalized or raw_text
    return raw_text, formatted, round(conf_pct, 2), plate_format, parsed


def _draw_cyber_bbox(
    img_rgb: np.ndarray,
    bbox: Tuple[int, int, int, int],
    label: str,
    is_valid: bool = True,
) -> None:
    """Draw a high-contrast cyber-blue/cyan bounding box with corner brackets and badge."""
    x1, y1, x2, y2 = bbox
    color = (0, 240, 255) if is_valid else (124, 58, 237)  # Cyan or Electric Purple
    accent = (0, 168, 255)
    h, w = img_rgb.shape[:2]
    thickness = max(2, int(round(min(h, w) * 0.0035)))

    # Main box
    cv2.rectangle(img_rgb, (x1, y1), (x2, y2), accent, thickness)

    # Highlighted corner brackets
    corner_len = max(10, min((x2 - x1) // 4, (y2 - y1) // 3, 28))
    c_thick = thickness + 2
    # Top-left
    cv2.line(img_rgb, (x1, y1), (x1 + corner_len, y1), color, c_thick)
    cv2.line(img_rgb, (x1, y1), (x1, y1 + corner_len), color, c_thick)
    # Top-right
    cv2.line(img_rgb, (x2, y1), (x2 - corner_len, y1), color, c_thick)
    cv2.line(img_rgb, (x2, y1), (x2, y1 + corner_len), color, c_thick)
    # Bottom-left
    cv2.line(img_rgb, (x1, y2), (x1 + corner_len, y2), color, c_thick)
    cv2.line(img_rgb, (x1, y2), (x1, y2 - corner_len), color, c_thick)
    # Bottom-right
    cv2.line(img_rgb, (x2, y2), (x2 - corner_len, y2), color, c_thick)
    cv2.line(img_rgb, (x2, y2), (x2, y2 - corner_len), color, c_thick)

    if label:
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = max(0.5, min(0.85, w / 1200.0))
        (tw, th), baseline = cv2.getTextSize(label, font, font_scale, 2)
        badge_y1 = max(0, y1 - th - baseline - 10)
        badge_y2 = max(th + baseline + 10, y1)
        badge_x2 = min(w - 1, x1 + tw + 16)
        cv2.rectangle(img_rgb, (x1, badge_y1), (badge_x2, badge_y2), (11, 20, 42), -1)
        cv2.rectangle(img_rgb, (x1, badge_y1), (badge_x2, badge_y2), color, 1)
        cv2.putText(
            img_rgb,
            label,
            (x1 + 8, badge_y2 - baseline - 4),
            font,
            font_scale,
            (240, 250, 255),
            2,
            cv2.LINE_AA,
        )


def detect_and_recognize(
    image_rgb: np.ndarray,
    model_path: str | Path = DEFAULT_MODEL_PATH,
    conf_threshold: float = 0.25,
    forced_format: Optional[str] = None,
) -> DetectionPipelineResult:
    """
    Run YOLO number plate detection followed by EasyOCR recognition and Indian
    state/RTO identification.
    """
    if image_rgb is None or image_rgb.size == 0:
        raise ValueError("Input image is empty.")

    model = load_yolo_model(model_path)
    reader = load_ocr_reader()

    img_h, img_w = image_rgb.shape[:2]
    bgr_input = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2BGR)
    results = model.predict(source=bgr_input, conf=conf_threshold, verbose=False)

    annotated = image_rgb.copy()
    candidates: List[PlateCandidate] = []

    if results and results[0].boxes is not None and len(results[0].boxes) > 0:
        boxes_xyxy = results[0].boxes.xyxy.cpu().numpy()
        confs = results[0].boxes.conf.cpu().numpy()

        # Sort detections by YOLO confidence descending
        order = np.argsort(-confs)
        for idx, det_i in enumerate(order):
            x1f, y1f, x2f, y2f = boxes_xyxy[det_i]
            yolo_conf_pct = round(float(confs[det_i]) * 100.0, 2)

            bw = max(1.0, x2f - x1f)
            bh = max(1.0, y2f - y1f)
            pad_x = int(round(bw * 0.04))
            pad_y = int(round(bh * 0.06))

            x1 = max(0, int(np.floor(x1f)) - pad_x)
            y1 = max(0, int(np.floor(y1f)) - pad_y)
            x2 = min(img_w, int(np.ceil(x2f)) + pad_x)
            y2 = min(img_h, int(np.ceil(y2f)) + pad_y)

            if x2 <= x1 or y2 <= y1:
                continue

            cropped = image_rgb[y1:y2, x1:x2].copy()
            raw_txt, formatted_txt, ocr_conf, plate_fmt, parsed = extract_plate_text(
                cropped, reader=reader, forced_format=forced_format
            )

            badge_text = formatted_txt if formatted_txt else f"Plate #{idx + 1}"
            _draw_cyber_bbox(
                annotated,
                (int(x1f), int(y1f), int(x2f), int(y2f)),
                f"{badge_text} ({yolo_conf_pct:.0f}%)",
                is_valid=parsed.is_valid,
            )

            candidates.append(
                PlateCandidate(
                    plate_index=idx,
                    bbox=(int(x1f), int(y1f), int(x2f), int(y2f)),
                    yolo_confidence=yolo_conf_pct,
                    ocr_confidence=ocr_conf,
                    raw_ocr_text=raw_txt,
                    recognized_text=formatted_txt,
                    plate_format=plate_fmt,
                    parsed=parsed,
                    cropped_rgb=cropped,
                )
            )

    return DetectionPipelineResult(
        original_rgb=image_rgb,
        annotated_rgb=annotated,
        plates=candidates,
        model_path=str(model_path),
    )
