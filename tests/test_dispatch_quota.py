"""Unit tests for litmine quota_guard: full-coverage quota regex, Resets-in parser, prefix check, turn caps."""
from __future__ import annotations

from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import quota_guard as qg  # noqa: E402


@pytest.mark.parametrize(
    "msg,expected_kind",
    [
        ("You've reached your 5-hour usage limit", "5h"),
        ("You've reached your weekly usage limit", "weekly"),
        ("Error: individual quota reached for workspace", "quota"),
        ("HTTP 429 Too Many Requests: rate limit exceeded", "quota"),
        ("Error: insufficient credits in billing account", "credits"),
        ("HTTP 402 payment required - out of credits", "credits"),
        ("RESOURCE_EXHAUSTED: exceeded your quota", "quota"),
        ("credit balance too low to run inference", "credits"),
        ("usage limit exceeded on tier", "quota"),
    ],
)
def test_quota_detection_covers_all_variants(msg: str, expected_kind: str) -> None:
    assert qg.is_quota_error(msg) is True
    assert qg.quota_kind(msg) == expected_kind


def test_non_quota_errors_are_not_flagged() -> None:
    assert qg.is_quota_error("FileNotFoundError: paper.pdf missing") is False
    assert qg.is_quota_error("ValueError: pdf_identity_unverified") is False


def test_parse_quota_reset_and_write_file(tmp_path: Path) -> None:
    s1 = qg.parse_quota_reset_s("You've reached your weekly usage limit. Resets in 5d 21h (Tue 12:33 AM)")
    assert s1 == 5 * 86400 + 21 * 3600

    s2 = qg.parse_quota_reset_s("5-hour limit. Resets in 2h 23m")
    assert s2 == 2 * 3600 + 23 * 60

    s3 = qg.parse_quota_reset_s("Transient 429 without reset hint")
    assert s3 is None

    qfile = tmp_path / "logs" / "quota_until"
    until = qg.write_quota_until(qfile, s2, "5h", sample="Resets in 2h 23m")
    content = qfile.read_text(encoding="utf-8")
    assert str(until) in content and "5h" in content


def test_static_prefix_stability_and_dynamic_rejection() -> None:
    static_top = "Rules:\n1. Never write 0 coords.\n2. Use paper_helper.\n--- TASK ---\n"
    good_batch = [
        static_top + "DOI: 10.1002/a\nPDF: a.pdf",
        static_top + "DOI: 10.1002/b\nPDF: b.pdf",
    ]
    assert qg.check_prefix_stability(good_batch, delimiter="--- TASK ---") == (True, "static_prefix_ok")

    bad_batch_ts = [
        "Time: 2026-12-02T10:00:00Z\nRules\n--- TASK ---\nDOI: a",
        "Time: 2026-12-02T10:00:00Z\nRules\n--- TASK ---\nDOI: b",
    ]
    ok_ts, reason_ts = qg.check_prefix_stability(bad_batch_ts, delimiter="--- TASK ---")
    assert not ok_ts and "dynamic_marker" in reason_ts

    bad_batch_drift = [
        "Rules Batch 1\n--- TASK ---\nDOI: a",
        "Rules Batch 2\n--- TASK ---\nDOI: b",
    ]
    ok_dr, reason_dr = qg.check_prefix_stability(bad_batch_drift, delimiter="--- TASK ---")
    assert not ok_dr and "prefix_drift" in reason_dr


def test_tiered_turn_caps_and_pilot_gate() -> None:
    assert qg.turn_cap_for_carrier("pass1_triage") <= 8
    assert qg.turn_cap_for_carrier("P2_table_or_text") <= 25
    assert qg.turn_cap_for_carrier("P1_open_si") <= 30
    assert qg.turn_cap_for_carrier("P3_1d_curve_figure") <= 60

    passed, ratio = qg.evaluate_cache_hit(tokens_input=23_670_000, tokens_cache_read=310_000_000)
    assert passed is True and ratio >= 0.90
