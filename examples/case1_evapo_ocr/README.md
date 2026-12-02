# Case 1: Two-Branch Pre-Screening + Mac-Native `vision_ocr` Rescue (`evapo`)

> **Problem**: Older pan evaporation papers (1960s–1990s) often ship as pure image-only PDFs with `0` embedded text characters. Naive keyword screens mark them `is_valid=no` and throw away decades of priceless Class A / E601 / D20 ground records.

---

## Step 1 — Split Text PDFs vs Image-Only PDFs (0 Token)

Run `scripts/prefilter_template.py` across your verified PDF store:

```bash
python3 scripts/prefilter_template.py /path/to/paper.pdf
```

- **Branch A (Text-Layer PDFs)**: Script scans all extracted text for pan evaporation terms, observation verbs, and exclusion domains (`--backtest` enforces `FN == 0`).
- **Branch B (Image-Only PDFs)**: Any PDF with `< 200` total chars (or `< 500` opening chars) is flagged `needs_ocr_check` — **never discarded**.

---

## Step 2 — Run Mac-Native `vision_ocr` (Apple Silicon Neural Engine, Zero Network)

`scripts/vision_ocr.swift` compiles into a Mac-native binary calling macOS built-in `Vision.VNRecognizeTextRequest` (`.accurate` recognition level). It runs directly on your Mac's **Neural Engine** — **no model downloads, no network calls**:

```bash
swiftc -O scripts/vision_ocr.swift -o scripts/vision_ocr
./scripts/vision_ocr page_8.png > page_8_ocr.json
```

Each JSON entry on stdout contains line `text`, `confidence`, and normalized bounding box (`x`, `y`, `w`, `h`):

```json
[
  {
    "text": "Observed Class A pan evaporation (1972-1976)",
    "confidence": 0.99,
    "x": 0.12, "y": 0.78, "w": 0.65, "h": 0.03
  }
]
```

Parse stdout via `parse_vision_ocr_stdout()`, cache to `data/processed/ocr_cache/{doi_slug}.json` (`ocr_done`), and re-run the **exact same keyword screen** on the OCR text.

---

## Step 3 — Merge Final Screening Queue & Populate Master Ledger

Use `merge_screening_branches()` to merge Branch A + Branch B into the final pre-screening queue before dispatching 1 sub-agent per paper. Inspect [`sample_manual_full_review.csv`](sample_manual_full_review.csv):
- **Row 1**: Text-branch Class A pan paper (`pan_type=Class_A`, `installation_type=above_ground`, verified coords `(36.12, 102.65)`).
- **Row 2**: 1978 image-only E601 scan rescued by `vision_ocr` (`ocr_done`), routed to `P3_1d_curve_figure`, **with missing coords strictly left empty `""`**.
- **Row 3**: ERA5 + Penman-Monteith product/formula study rejected at `is_valid=no`.
