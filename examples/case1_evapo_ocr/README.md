# Case 1: Three-Layer Master Ledger + Apple Vision Offline OCR Rescue (`evapo`)

> **Problem**: Older pan evaporation papers (1960s–1990s) often ship as pure raster-scanned PDFs with `0` embedded text characters. Naive keyword screens mark them `is_valid=no` and throw away decades of priceless Class A / E601 / D20 ground records.

---

## Step 1 — Run Stage 0-A Prefilter (0 Token) + Backtest Gate

Run `scripts/prefilter_template.py` across your verified PDF store:

```bash
python3 scripts/prefilter_template.py /path/to/paper.pdf
```

- **Clearly unrelated non-hydrology papers** (`thin-film evaporation`, `perovskite`, `clinical trial`) → `skip_non_target` (`0` LLM tokens).
- **Low-text scans** (`total_chars < 200` or `< 500` chars on pages 1–3) → automatically routed to **`needs_ocr_check`** instead of dropped!
- **Backtest rule**: Before editing any exclusion regex, verify `backtest_confusion_matrix(...)["fn"] == 0`.

---

## Step 2 — Run Local Offline OCR (Stage 0-B)

On macOS, compile and run Apple Vision natively (`0` LLM tokens, offline):

```bash
swiftc -O scripts/vision_ocr.swift -o scripts/vision_ocr
./scripts/vision_ocr page_8.png > page_8_ocr.json
```

Cache all page texts to `data/processed/ocr_cache/{doi_slug}.json`, mark `keyword_screen_status="ocr_done"`, and re-run Substep 1 screening against the cached OCR text.

---

## Step 3 — Populate the Three-Layer Master Ledger

Inspect [`sample_manual_full_review.csv`](sample_manual_full_review.csv):
- **Row 1**: Modern Class A pan paper (`pan_type=Class_A`, `installation_type=above_ground`, `wire_mesh_screen=no`, verified coords `(36.12, 102.65)`).
- **Row 2**: 1978 scanned E601 pan archive rescued by `ocr_done`, routed to `P3_1d_curve_figure`, **with missing coords strictly left empty `""`** and output named `unknown_longitude_unknown_latitude_...csv` (never `0` or `0.0`!).
- **Row 3**: ERA5 + Penman-Monteith product/formula study rejected at `is_valid=no`.
