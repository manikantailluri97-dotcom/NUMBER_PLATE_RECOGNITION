"""Indian vehicle number plate parser, validator, and State/UT/RTO lookup."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional


# Indian State and Union Territory registration codes
INDIAN_STATES_AND_UTS = {
    "AP": "Andhra Pradesh",
    "AR": "Arunachal Pradesh",
    "AS": "Assam",
    "BR": "Bihar",
    "CG": "Chhattisgarh",
    "CH": "Chandigarh",
    "DD": "Dadra and Nagar Haveli and Daman and Diu",
    "DL": "Delhi",
    "GA": "Goa",
    "GJ": "Gujarat",
    "HR": "Haryana",
    "HP": "Himachal Pradesh",
    "JH": "Jharkhand",
    "JK": "Jammu and Kashmir",
    "KA": "Karnataka",
    "KL": "Kerala",
    "LA": "Ladakh",
    "LD": "Lakshadweep",
    "MH": "Maharashtra",
    "ML": "Meghalaya",
    "MN": "Manipur",
    "MP": "Madhya Pradesh",
    "MZ": "Mizoram",
    "NL": "Nagaland",
    "OD": "Odisha",
    "OR": "Odisha",
    "PB": "Punjab",
    "PY": "Puducherry",
    "RJ": "Rajasthan",
    "SK": "Sikkim",
    "TN": "Tamil Nadu",
    "TS": "Telangana",
    "TG": "Telangana",
    "TR": "Tripura",
    "UK": "Uttarakhand",
    "UA": "Uttarakhand",
    "UP": "Uttar Pradesh",
    "WB": "West Bengal",
    "AN": "Andaman and Nicobar Islands",
}


# OCR character correction maps
DIGIT_TO_LETTER = {
    "0": "O",
    "1": "I",
    "2": "Z",
    "5": "S",
    "6": "G",
    "8": "B",
}

LETTER_TO_DIGIT = {
    "O": "0",
    "Q": "0",
    "D": "0",
    "I": "1",
    "L": "1",
    "Z": "2",
    "S": "5",
    "G": "6",
    "B": "8",
}


_STD_PLATE_RE = re.compile(
    r"^([A-Z]{2})(\d{1,2})([A-Z]{0,3})(\d{1,4})$"
)

_BH_PLATE_RE = re.compile(
    r"^(\d{2})BH(\d{4})([A-Z]{1,2})$"
)


@dataclass
class ParsedIndianPlate:
    raw_text: str
    normalized: str
    compact: str
    country: str
    state_code: Optional[str]
    state: Optional[str]
    rto_code: Optional[str]
    series: Optional[str]
    number: Optional[str]
    is_valid: bool
    format_hint: str


def clean_alphanumeric(text: str) -> str:
    """Remove spaces and special characters from OCR text."""

    if not text:
        return ""

    text = text.upper()
    text = re.sub(r"[^A-Z0-9]", "", text)

    # Remove IND badge only when a valid state code follows it
    if text.startswith("IND") and len(text) > 5:
        remaining = text[3:]

        possible_state = remaining[:2]

        if possible_state in INDIAN_STATES_AND_UTS:
            text = remaining

    return text


def _repair_state_code(code: str) -> str:
    """Correct common OCR mistakes in the first two characters."""

    repaired = ""

    for char in code:
        repaired += DIGIT_TO_LETTER.get(char, char)

    return repaired


def _repair_digits(value: str) -> str:
    """Correct common OCR mistakes in numeric positions."""

    repaired = ""

    for char in value:
        repaired += LETTER_TO_DIGIT.get(char, char)

    return repaired


def _try_position_aware_repair(text: str) -> str:
    """Try correcting OCR characters according to plate positions."""

    if len(text) < 7:
        return text

    state_part = _repair_state_code(text[:2])

    remaining = text[2:]

    match = re.match(r"^([A-Z0-9]{1,2})(.*)$", remaining)

    if not match:
        return text

    rto_part = _repair_digits(match.group(1))
    rest = match.group(2)

    return state_part + rto_part + rest


def _format_standard(
    state_code: str,
    rto_code: str,
    series: str,
    number: str,
) -> str:
    """Format a standard Indian registration number."""

    return f"{state_code} {rto_code} {series} {number}".strip()


def parse_indian_plate(
    text: str,
    allow_ocr_repair: bool = True,
) -> ParsedIndianPlate:
    """Parse and validate an Indian vehicle registration number."""

    raw_text = text or ""

    compact = clean_alphanumeric(raw_text)

    if allow_ocr_repair:
        repaired = _try_position_aware_repair(compact)

        if repaired[:2] in INDIAN_STATES_AND_UTS:
            compact = repaired

    # Default unidentified result
    result = ParsedIndianPlate(
        raw_text=raw_text,
        normalized=compact,
        compact=compact,
        country="Unknown",
        state_code=None,
        state=None,
        rto_code=None,
        series=None,
        number=None,
        is_valid=False,
        format_hint="Unverified Format",
    )

    # Bharat Series registration format
    bh_match = _BH_PLATE_RE.fullmatch(compact)

    if bh_match:
        year, bh_number, series = bh_match.groups()

        result.normalized = (
            f"{year} BH {bh_number} {series}"
        )
        result.compact = compact
        result.country = "India"
        result.format_hint = "Bharat Series"
        result.is_valid = True

        return result

    # Standard Indian registration format
    match = _STD_PLATE_RE.fullmatch(compact)

    if not match:
        return result

    state_code, rto_code, series, number = match.groups()

    # Validate state code
    if state_code not in INDIAN_STATES_AND_UTS:
        return result

    # Validate RTO number
    if not rto_code.isdigit():
        return result

    if int(rto_code) < 1 or int(rto_code) > 99:
        return result

    # Validate registration number
    if not number.isdigit():
        return result

    if int(number) < 1:
        return result

    state_name = INDIAN_STATES_AND_UTS[state_code]

    normalized = _format_standard(
        state_code,
        rto_code.zfill(2),
        series,
        number.zfill(4),
    )

    result = ParsedIndianPlate(
        raw_text=raw_text,
        normalized=normalized,
        compact=compact,
        country="India",
        state_code=state_code,
        state=state_name,
        rto_code=rto_code.zfill(2),
        series=series,
        number=number.zfill(4),
        is_valid=True,
        format_hint="Standard Indian Registration",
    )

    return result


def normalize_for_uniqueness(text: str) -> str:
    """Return a normalized value for duplicate checking."""

    parsed = parse_indian_plate(text)

    if parsed.is_valid:
        return parsed.compact

    return clean_alphanumeric(text)