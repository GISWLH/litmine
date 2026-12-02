# Case 2: 1,000-Paper Two-Stage Relay & P1–P4 Carrier Triage (`do`)

> **Why single-pass extraction fails**: Around 50% of search-retrieved hydrology papers only report model simulations, remote-sensing products, or lab tank microcosms. Sending every PDF through high-cost multimodal extraction burns rate limits after ~140–200 papers.

---

## Stage 1 — Fast Text-Only Observation Early-Stop (`<= 6–8` Turns)

Feed only title, abstract, methods, data availability, and `hint_pages` extracted by `prefilter_template.py` to a `flash` / `low` tier agent (with image rendering strictly disabled):

1. **Models / Remote Sensing / Lab Bench (`is_valid="no"`)**: Early-stop immediately (~39% of corpus).
2. **Pure Public Network Reuse (`is_valid="existing_station"`)**: USGS / FLUXNET / EEA / national monitoring portals without independent measurements → early-stop (~12.5%).
3. **Independent Field Observations (`is_valid="yes"`)**: Assign exact carrier tier + target pages (~48.5%):
   - **`P1_open_si`**: Raw datasets on Zenodo / PANGAEA / Dryad / Figshare.
   - **`P2_table_or_text`**: Tables & prose values (`dump-pages` targeted pages).
   - **`P3_1d_curve_figure`**: 1D time series & vertical profiles → [Case 3: Plotback](../../examples/case3_plotback_checkpoint/README.md).
   - **`P4_unextractable_figure`**: 2D spatial contours / scatter clouds → document figure ID & exit fast.

## Result

- **51.5%** of non-target or duplicate-network papers stopped cleanly before heavy Stage 2 extraction.
- **>80% compute reduction** while capturing domain extensions (`water_body_type`, `sample_depth_m`, `analytical_method`, `instrument_model`).
