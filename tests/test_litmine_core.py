"""Unit tests for litmine: 3-layer ledger, strict empty-coord rule, prefilter FN==0, and conservation law."""
from __future__ import annotations

import csv
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import prefilter_template as pf  # noqa: E402
import qc_checkpoint_template as qc  # noqa: E402

SAMPLE_COLS = [
    "station_name", "latitude", "longitude", "date", "variable",
    "value", "unit", "data_type", "source_doi", "extraction_error",
]


def test_coordinate_policy_rejects_zeros_and_partials() -> None:
    assert qc.validate_coordinate_pair("", "") == (True, "empty_for_stage4")
    assert qc.validate_coordinate_pair("36.12", "102.65") == (True, "numeric_ok")

    ok, msg = qc.validate_coordinate_pair("0", "0")
    assert not ok and "zero" in msg

    ok2, msg2 = qc.validate_coordinate_pair("0.0", "102.65")
    assert not ok2 and "zero" in msg2

    ok3, msg3 = qc.validate_coordinate_pair("36.12", "")
    assert not ok3 and msg3 == "partial_lat_or_lon"


def test_prefilter_routes_low_text_scan_and_keeps_fn_zero() -> None:
    scan_pages = ["", ""]  # 0 extractable characters
    res_scan = pf.classify_text_pages(scan_pages)
    assert res_scan.decision == "needs_ocr_check"

    non_hydro_pages = [
        "Perovskite thin-film deposition by vacuum evaporation for solar cell efficiency " * 8,
        "Photocatalysis and supercapacitor electrode characterization " * 6,
    ]
    res_skip = pf.classify_text_pages(non_hydro_pages)
    assert res_skip.decision == "skip_non_target"

    obs_pages = [
        "In-situ Class A pan evaporation observed at mountain station in 1982. See Table 1 " * 6,
    ]
    res_pos = pf.classify_text_pages(obs_pages)
    assert res_pos.decision == "pass_to_stage1"
    assert 1 in res_pos.hint_pages

    cm = pf.backtest_confusion_matrix([
        (obs_pages, True),
        (scan_pages, True),
        (non_hydro_pages, False),
    ])
    assert cm["fn"] == 0
    assert cm["routed_ocr"] == 1
    assert cm["tn"] == 1


def test_qc_audit_output_csv_with_empty_occluded_and_sugar(tmp_path: Path) -> None:
    sugar_dir = tmp_path / "Sugar"
    sugar_dir.mkdir()
    for suffix in ("_original.png", "_recreated.png", "_comparison.png"):
        (sugar_dir / f"hyp_1978_fig4{suffix}").write_bytes(b"PNG")

    sample_src = ROOT / "examples" / "case3_plotback_checkpoint" / "sample_output_longtable.csv"
    dest = tmp_path / "unknown_longitude_unknown_latitude_10.1002_hyp.1978.001_station_a.csv"
    dest.write_text(sample_src.read_text(encoding="utf-8"), encoding="utf-8")

    ok, reasons = qc.audit_output_csv(dest, required_columns=SAMPLE_COLS, sugar_dir=sugar_dir)
    assert ok, f"Unexpected QC reasons: {reasons}"


def test_qc_master_ledger_conservation_law() -> None:
    sample_ledger = ROOT / "examples" / "case1_evapo_ocr" / "sample_manual_full_review.csv"
    with sample_ledger.open("r", encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))

    ok, errs = qc.audit_master_ledger(rows, downloaded_count=3)
    assert ok, f"Unexpected ledger audit errors: {errs}"

    ok_bad, errs_bad = qc.audit_master_ledger(rows, downloaded_count=4)
    assert not ok_bad
    assert any("conservation_law_broken" in e for e in errs_bad)
