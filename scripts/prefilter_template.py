#!/usr/bin/env python3
"""Zero-token Stage 0-A PDF prefilter & Stage 0-B scanned-PDF OCR router with FN==0 backtest."""
from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

try:
    import pymupdf as fitz
except ImportError:  # pragma: no cover
    import fitz

DEFAULT_TARGET_RE = re.compile(
    r"(pan\s*evaporation|class[\s\-]*a\s*(?:pan|evapor)|e[\s\-]?601|ggi[\s\-]?3000|"
    r"dissolved\s+oxygen|winkler\s+titration|water\s+table\s+depth|eddy\s+covariance|"
    r"evaporimeter|蒸发皿|溶解氧)",
    re.I,
)
DEFAULT_OBSERVATION_RE = re.compile(
    r"(observed|measured|field\s+(?:campaign|station|measurement)|in[\s\-]*situ|monitoring\s+site|station\s+record)",
    re.I,
)
DEFAULT_NON_TARGET_DOMAIN_RE = re.compile(
    r"(thin[\s\-]*film|vacuum\s+evaporat|perovskite|solar\s*cell|photocatalys|supercapacitor|"
    r"clinical\s+trial|patient\s+cohort|black\s*hole|quantum\s+dot)",
    re.I,
)
TABLE_OR_FIG_HINT_RE = re.compile(r"\b(?:Table|Fig\.?|Figure)\s*\d+\b", re.I)


@dataclass
class PrefilterResult:
    decision: str          # "pass_to_stage1" | "skip_non_target" | "needs_ocr_check" | "ambiguous_review"
    reason: str
    total_chars: int
    opening_chars: int
    target_hits: int
    observation_hits: int
    exclusion_hits: int
    hint_pages: list[int]


def extract_pdf_pages_text(pdf_path: Path, max_pages: int = 60) -> list[str]:
    """Stream text per page up to max_pages and close immediately to keep memory bounded."""
    pages: list[str] = []
    with fitz.open(pdf_path) as doc:
        for i, page in enumerate(doc):
            if i >= max_pages:
                break
            pages.append(page.get_text("text") or "")
    return pages


def is_image_only_pdf_pages(pages: list[str]) -> bool:
    """Split text-layer PDFs from image-only/scanned PDFs before keyword screening."""
    opening_chars = sum(len(p.strip()) for p in pages[:3])
    total_chars = sum(len(p.strip()) for p in pages)
    return total_chars < 200 or (len(pages) >= 3 and opening_chars < 500)


def parse_vision_ocr_stdout(raw_json: str, min_confidence: float = 0.0) -> str:
    """Parse Mac `vision_ocr` stdout JSON (text, confidence, x/y/w/h) into clean page text."""
    entries = json.loads(raw_json or "[]")
    if not isinstance(entries, list):
        raise ValueError("vision_ocr_stdout_must_be_json_list")
    lines: list[str] = []
    for item in entries:
        if not isinstance(item, dict):
            continue
        conf = float(item.get("confidence", 1.0))
        text = str(item.get("text") or "").strip()
        if text and conf >= min_confidence:
            lines.append(text)
    return "\n".join(lines)


def merge_screening_branches(
    text_branch_rows: Iterable[dict[str, object]],
    ocr_branch_rows: Iterable[dict[str, object]],
) -> dict[str, object]:
    """Merge Branch A (text PDFs) and Branch B (Mac vision_ocr + keyword screen) into final triage queue."""
    merged_by_doi: dict[str, dict[str, object]] = {}
    for source_branch, rows in (("text_pdf", text_branch_rows), ("vision_ocr", ocr_branch_rows)):
        for row in rows:
            doi = str(row.get("doi") or "").strip().lower()
            if not doi:
                continue
            item = dict(row)
            item.setdefault("branch", source_branch)
            merged_by_doi[doi] = item

    records = list(merged_by_doi.values())
    passed = [r for r in records if r.get("decision") in ("pass_to_stage1", "ambiguous_review", "passed")]
    rejected = [r for r in records if r.get("decision") in ("skip_non_target", "rejected")]
    return {
        "total": len(records),
        "passed_count": len(passed),
        "rejected_count": len(rejected),
        "from_text": sum(1 for r in records if r.get("branch") == "text_pdf"),
        "from_ocr": sum(1 for r in records if r.get("branch") == "vision_ocr"),
        "passed_queue": passed,
        "rejected_queue": rejected,
    }


def classify_text_pages(
    pages: list[str],
    target_re: re.Pattern[str] = DEFAULT_TARGET_RE,
    observation_re: re.Pattern[str] = DEFAULT_OBSERVATION_RE,
    exclusion_re: re.Pattern[str] = DEFAULT_NON_TARGET_DOMAIN_RE,
) -> PrefilterResult:
    """Classify a PDF using Stage 0-A / 0-B rules (never discard low-text scans)."""
    opening_chars = sum(len(p.strip()) for p in pages[:3])
    full_text = "\n".join(pages)
    total_chars = len(full_text.strip())

    # Substep 2 safety net: route image-only/low-text PDFs to Mac-native vision_ocr
    if is_image_only_pdf_pages(pages):
        return PrefilterResult(
            decision="needs_ocr_check",
            reason=f"low_text_scan(total={total_chars},open3={opening_chars})",
            total_chars=total_chars,
            opening_chars=opening_chars,
            target_hits=0,
            observation_hits=0,
            exclusion_hits=0,
            hint_pages=[],
        )

    target_hits = len(target_re.findall(full_text))
    observation_hits = len({m.group(0).lower() for m in observation_re.finditer(full_text)})
    exclusion_hits = len({m.group(0).lower() for m in exclusion_re.finditer(full_text)})

    hint_pages = [
        idx + 1
        for idx, ptxt in enumerate(pages)
        if (target_re.search(ptxt) or observation_re.search(ptxt)) and TABLE_OR_FIG_HINT_RE.search(ptxt)
    ]

    if target_hits > 0:
        return PrefilterResult(
            decision="pass_to_stage1",
            reason=f"target_hits={target_hits},obs={observation_hits}",
            total_chars=total_chars,
            opening_chars=opening_chars,
            target_hits=target_hits,
            observation_hits=observation_hits,
            exclusion_hits=exclusion_hits,
            hint_pages=hint_pages,
        )
    if exclusion_hits >= 3 and observation_hits == 0:
        return PrefilterResult(
            decision="skip_non_target",
            reason=f"exclusion_terms={exclusion_hits},target=0,obs=0",
            total_chars=total_chars,
            opening_chars=opening_chars,
            target_hits=0,
            observation_hits=0,
            exclusion_hits=exclusion_hits,
            hint_pages=[],
        )
    return PrefilterResult(
        decision="ambiguous_review",
        reason=f"ambiguous(target=0,obs={observation_hits},excl={exclusion_hits})",
        total_chars=total_chars,
        opening_chars=opening_chars,
        target_hits=0,
        observation_hits=observation_hits,
        exclusion_hits=exclusion_hits,
        hint_pages=hint_pages,
    )


def backtest_confusion_matrix(samples: Iterable[tuple[list[str], bool]]) -> dict[str, int]:
    """Evaluate prefilter decisions against human-verified ground truth (true=has observation).

    Requires FN == 0 (never skip a true positive via Stage 0 code skip rules).
    """
    tp = fp = tn = fn = routed_ocr = 0
    for pages, is_positive in samples:
        res = classify_text_pages(pages)
        if res.decision == "needs_ocr_check":
            routed_ocr += 1
            if is_positive:
                tp += 1  # Safe: routed to offline OCR rather than discarded
            else:
                fp += 1
        elif res.decision == "skip_non_target":
            if is_positive:
                fn += 1
            else:
                tn += 1
        else:
            if is_positive:
                tp += 1
            else:
                fp += 1
    return {"tp": tp, "fp": fp, "tn": tn, "fn": fn, "routed_ocr": routed_ocr}


def main() -> int:
    ap = argparse.ArgumentParser(description="0-Token Stage 0-A prefilter & scanned-PDF OCR router.")
    ap.add_argument("pdf", type=Path, help="Path to PDF file")
    ap.add_argument("--max-pages", type=int, default=60)
    args = ap.parse_args()

    pages = extract_pdf_pages_text(args.pdf, max_pages=args.max_pages)
    res = classify_text_pages(pages)
    print(json.dumps(res.__dict__, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
