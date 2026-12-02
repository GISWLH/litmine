# Case 3: P3 Curve Digitization via GISWLH/plotback + Serial Checkpoint

> **Core rule**: Never interpolate occluded curve segments, always visually inspect both the cropped source and `*_comparison.png`, and strictly run `qc_* -> sync_* -> qc_* --audit-final` in order.

---

## Step 1 — Mandatory 5-Step Plotback Loop (`P3_1d_curve_figure`)

Using [`GISWLH/plotback`](https://github.com/GISWLH/plotback) (`digitizer` CLI):

1. **Crop + 1st Visual Check**: Run `render-figure` tightly around the panel, then inspect the cropped image via `read_file` to verify units, legend colors, and line styles.
2. **`preflight` Gate (~1 s)**: If `preflight` outputs `reject`, stop immediately and mark `checked_unextractable` / `pending_extraction`.
3. **Calibrate + Legend Exclusion + `unmix`**:
   - Anchor ticks with `suggest-anchors` (`R² >= 0.995`);
   - Mask every opaque legend swatch & label;
   - Use **`colour_model="unmix"`** (plus `--competitor` / `--style` / `--tres daily` / `--x-endpoints` as needed);
   - **Leave occluded spans empty `""`** (see row 3 in [`sample_output_longtable.csv`](sample_output_longtable.csv)).
4. **Emit Staging Output + Sugar Triplet**: Write CSV with `stem=...` provenance into `Result/staging/Output/` and `_original.png`, `_recreated.png`, `_comparison.png` into `Result/staging/Sugar/`.
5. **2nd Visual Check (`*_comparison.png`)**: Visually confirm overlay alignment via `read_file`. Never loosen thresholds on failure; clean and retry at most once.

---

## Step 2 — Strict Serial Checkpoint (No Concurrent Writers in `staging/`)

```bash
# 1. Zero-trust QC & promotion from Result/staging/ -> Result/Output/ & Result/Sugar/
python3 scripts/qc_*_outputs.py

# 2. Atomic ledger sync ONLY AFTER QC finishes (never run sync before qc!)
python3 scripts/sync_*_ledgers.py

# 3. Read-only final audit asserting quarantined == 0 and downloaded == studied + not_studied
python3 scripts/qc_*_outputs.py --audit-final
```

Test the QC validator directly with `scripts/qc_checkpoint_template.py`.
