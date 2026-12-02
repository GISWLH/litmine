#!/usr/bin/env python3
"""Quota/billing error detection, Resets-in parser, static-prefix guard, and tiered turn-cap policy."""
from __future__ import annotations

import re
import time
from pathlib import Path

QUOTA_RE = re.compile(
    r"(?:insufficient\s+credits|out\s+of\s+credits|credit\s+balance|payment\s+required|"
    r"resource_exhausted|insufficient_quota|quota\s+(?:reached|exceeded)|exceeded\s+your\s+quota|"
    r"rate\s*limit|too\s+many\s+requests|\b429\b|"
    r"usage\s+limit|5-?hour\s+(?:usage\s+)?limit|weekly\s+(?:usage\s+)?limit|"
    r"reached\s+your\s+\S*\s*limit|billing)",
    re.I,
)

# Matches e.g. "Resets in 5d 21h (Tue 12:33 AM)" or "Resets in 2h 23m" or "Resets in 45m"
QUOTA_RESET_IN_RE = re.compile(
    r"Resets\s+in\s+(?:(\d+)\s*d(?:ays?)?)?\s*(?:(\d+)\s*h(?:ours?)?)?\s*(?:(\d+)\s*m(?:in(?:utes?)?)?)?",
    re.I,
)

DYNAMIC_PREFIX_MARKERS = (
    re.compile(r"\b20\d{2}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}"),  # ISO timestamp
    re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I),  # UUID
    re.compile(r"\b(?:batch|queue)[\s_#:-]+\d+\s*/\s*\d+\b", re.I),  # dynamic queue index
)

TIERED_TURN_CAPS = {
    "pass1_triage": 8,
    "P2_table_or_text": 25,
    "P1_open_si": 30,
    "P3_1d_curve_figure": 60,
    "P4_unextractable_figure": 8,
}


def is_quota_error(text: str) -> bool:
    """Return True if stdout/stderr indicates a quota, credit, billing, or 429 rate limit."""
    return bool(QUOTA_RE.search(text or ""))


def quota_kind(text: str) -> str:
    """Classify the billing/limit pool exhausted from provider message."""
    t = (text or "").lower()
    if "weekly" in t:
        return "weekly"
    if "5-hour" in t or "5 hour" in t or "5h" in t:
        return "5h"
    if "credit" in t or "billing" in t or "payment required" in t:
        return "credits"
    return "quota"


def parse_quota_reset_s(text: str) -> int | None:
    """Parse 'Resets in Xd Yh Zm' duration into seconds, or None if unavailable."""
    m = QUOTA_RESET_IN_RE.search(text or "")
    if not m:
        return None
    days, hours, mins = (int(x) if x else 0 for x in m.groups())
    total = days * 86400 + hours * 3600 + mins * 60
    return total if total > 0 else None


def write_quota_until(path: Path, reset_s: int, kind: str, sample: str = "", buffer_s: int = 120) -> int:
    """Persist target Unix wake timestamp (+clock skew buffer) for the queue supervisor."""
    until = int(time.time()) + int(reset_s) + int(buffer_s)
    path.parent.mkdir(parents=True, exist_ok=True)
    iso = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(until))
    note = (sample or "").strip().replace("\n", " ")[:200]
    path.write_text(f"{until}  {kind}  {iso}\n# {note}\n", encoding="utf-8")
    return until


def turn_cap_for_carrier(carrier: str) -> int:
    """Return bounded turn cap for a stage/carrier instead of blanket --max-turns 120."""
    if carrier not in TIERED_TURN_CAPS:
        raise ValueError(f"unknown_carrier:{carrier}")
    return TIERED_TURN_CAPS[carrier]


def check_prefix_stability(prompts: list[str], delimiter: str = "---") -> tuple[bool, str]:
    """Ensure every prompt in a batch shares a byte-identical static prefix before variable delimiter."""
    if not prompts:
        return False, "empty_prompt_batch"

    prefixes: list[str] = []
    for p in prompts:
        idx = p.find(delimiter)
        if idx <= 0:
            return False, "missing_static_prefix_delimiter"
        prefixes.append(p[:idx])

    base = prefixes[0]
    for i, pref in enumerate(prefixes[1:], start=1):
        if pref != base:
            return False, f"prefix_drift_at_item_{i}"

    for pat in DYNAMIC_PREFIX_MARKERS:
        if pat.search(base):
            return False, f"dynamic_marker_in_prefix:{pat.pattern}"

    return True, "static_prefix_ok"


def evaluate_cache_hit(tokens_input: int, tokens_cache_read: int, min_ratio: float = 0.90) -> tuple[bool, float]:
    """Verify the 5-paper headless pilot achieves >= 90% prompt cache hit rate."""
    denom = tokens_input + tokens_cache_read
    if denom <= 0:
        return False, 0.0
    ratio = tokens_cache_read / denom
    return ratio >= min_ratio, round(ratio, 4)
