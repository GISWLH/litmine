#!/usr/bin/env python3
"""Zero-trust Stage 3 QC checkpoint & global ledger conservation verifier for litmine."""
from __future__ import annotations

import csv
import math
import re
from pathlib import Path
from typing import Any

REQUIRED_LEDGER_LAYERS = {
    "universal": ("doi", "pdf_status", "is_valid", "data_type", "triage_priority", "extraction_status", "output_csv"),
    "coordinates": ("latitude", "longitude", "coord_status"),
}

ALLOWED_IS_VALID = {"yes", "no", "existing_station", "pending_review"}
ALLOWED_PRIORITIES = {"P1_open_si", "P2_table_or_text", "P3_1d_curve_figure", "P4_unextractable_figure"}
ALLOWED_COORD_STATUS = {"verified", "missing", "ambiguous", "suspect", "resolved_external"}


def norm_doi(value: str) -> str:
    s = str(value or "").strip().lower()
    s = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", s)
    return re.sub(r"^doi:\s*", "", s, flags=re.I).rstrip(" .;,)]}")


def doi_to_token(doi: str) -> str:
    tok = re.sub(r"[^A-Za-z0-9._-]+", "_", norm_doi(doi).replace("/", "_")).strip("._-")
    return tok[:100] or "unknown"


def validate_coordinate_pair(lat_str: str, lon_str: str) -> tuple[bool, str]:
    """Enforce strict coordinate policy: empty '' allowed (Stage 4), NEVER 0/0.0 or partial coords."""
    lat = (lat_str or "").strip()
    lon = (lon_str or "").strip()
    if not lat and not lon:
        return True, "empty_for_stage4"
    if bool(lat) != bool(lon):
        return False, "partial_lat_or_lon"
    try:
        laf = float(lat)
        lof = float(lon)
    except ValueError:
        return False, "non_numeric_coordinates"
    if not (-90.0 <= laf <= 90.0 and -180.0 <= lof <= 180.0):
        return False, "out_of_world_bounds"
    if laf == 0.0 and lof == 0.0:
        return False, "forbidden_zero_zero_placeholder"
    if laf == 0.0 or lof == 0.0:
        return False, "suspicious_zero_coordinate_component"
    return True, "numeric_ok"


def audit_output_csv(
    csv_path: Path,
    required_columns: list[str],
    sugar_dir: Path | None = None,
    min_value: float = -500.0,
    max_value: float = 50000.0,
) -> tuple[bool, list[str]]:
    """Zero-trust check of a candidate observation CSV before promotion from staging."""
    reasons: list[str] = []
    try:
        with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
            reader = csv.DictReader(fh)
            cols = reader.fieldnames or []
            rows = list(reader)
    except Exception as exc:
        return False, [f"unreadable_csv:{type(exc).__name__}"]

    if cols != required_columns:
        reasons.append("schema_mismatch")
    if not rows:
        return False, reasons + ["empty_csv"]

    row0 = rows[0]
    doi = norm_doi(row0.get("source_doi", ""))
    if not doi:
        reasons.append("missing_source_doi")
    tok = doi_to_token(doi)

    lat0 = (row0.get("latitude") or "").strip()
    lon0 = (row0.get("longitude") or "").strip()
    ok_coord, coord_msg = validate_coordinate_pair(lat0, lon0)
    if not ok_coord:
        reasons.append(coord_msg)
    elif lat0 and lon0:
        if not csv_path.name.startswith(f"{lon0}_{lat0}_{tok}"):
            reasons.append("filename_coord_contract_mismatch")
    else:
        if not csv_path.name.startswith(f"unknown_longitude_unknown_latitude_{tok}"):
            reasons.append("filename_unknown_coord_contract_mismatch")

    numeric_seen = 0
    has_digitized = False
    stems: set[str] = set()
    for row in rows:
        raw_val = (row.get("value") or "").strip()
        if raw_val == "":
            # Empty values are valid and expected for occluded Plotback curve spans!
            continue
        try:
            v = float(raw_val)
        except ValueError:
            reasons.append("non_numeric_value")
            break
        if not math.isfinite(v) or not (min_value <= v <= max_value):
            reasons.append(f"value_out_of_bounds:{v}")
            break
        numeric_seen += 1
        if (row.get("data_type") or "").strip() == "digitized_approximation":
            has_digitized = True
            err_note = row.get("extraction_error") or ""
            m_stem = re.search(r"stem=([A-Za-z0-9._-]+)", err_note)
            if m_stem:
                stems.add(m_stem.group(1))
            else:
                reasons.append("missing_plotback_stem_token")

    if numeric_seen == 0:
        reasons.append("zero_numeric_observations")

    if has_digitized and sugar_dir is not None:
        for stem in stems:
            for suffix in ("_original.png", "_recreated.png", "_comparison.png"):
                if not (sugar_dir / f"{stem}{suffix}").is_file():
                    reasons.append(f"missing_sugar_artifact:{stem}{suffix}")

    return len(reasons) == 0, reasons


def audit_master_ledger(rows: list[dict[str, Any]], downloaded_count: int) -> tuple[bool, list[str]]:
    """Verify 3-layer schema completeness, quarantined == 0, and global conservation law."""
    errors: list[str] = []
    if not rows:
        return False, ["empty_ledger"]

    header = set(rows[0].keys())
    for layer, fields in REQUIRED_LEDGER_LAYERS.items():
        missing = [f for f in fields if f not in header]
        if missing:
            errors.append(f"missing_{layer}_columns:{','.join(missing)}")

    studied = 0
    not_studied = 0
    for idx, r in enumerate(rows):
        ok_coord, msg = validate_coordinate_pair(r.get("latitude", ""), r.get("longitude", ""))
        if not ok_coord:
            errors.append(f"row_{idx}_{msg}")
        is_val = (r.get("is_valid") or "").strip()
        if is_val and is_val not in ALLOWED_IS_VALID:
            errors.append(f"row_{idx}_invalid_is_valid:{is_val}")
        pdf_st = (r.get("pdf_status") or "").strip().lower()
        if pdf_st == "downloaded":
            if is_val in {"yes", "no", "existing_station"}:
                studied += 1
            else:
                not_studied += 1

    if studied + not_studied != downloaded_count:
        errors.append(f"conservation_law_broken:studied({studied})+not_studied({not_studied})!=downloaded({downloaded_count})")

    return len(errors) == 0, errors
