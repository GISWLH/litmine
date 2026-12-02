<div align="center">

<img src="assets/brand/banner.png" alt="litmine — PDFs in. Audited CSVs out." width="100%">

### From raw academic PDFs to audited scientific datasets: 3-layer master ledgers, 0-token prefiltering, offline OCR, and Plotback curve digitization.

[![CI](https://github.com/GISWLH/litmine/actions/workflows/ci.yml/badge.svg)](https://github.com/GISWLH/litmine/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-142723)
![License](https://img.shields.io/badge/license-MIT-86efac)
[![Agent Skill](https://img.shields.io/badge/agent%20skill-Claude%20Code%20%7C%20Codex-0284c7)](SKILL.md)
[![Plotback](https://img.shields.io/badge/digitizer-GISWLH%2Fplotback-ec4899)](https://github.com/GISWLH/plotback)

[简体中文](README.md) · **English**

[Quick Start](#quick-start) · [Pipeline Map](#end-to-end-pipeline-map) · [Module Guide](#module-by-module-usage) · [Case Studies](#case-studies--tutorials) · [Agent Setup](#use-as-an-ai-agent-skill) · [Stack](#the-litmine-4-repo-stack)

</div>

---

Turning thousands of scientific PDFs into a clean, publication-ready observational database typically breaks in predictable ways: legacy 1970s scanned journals get thrown out because text search finds zero hits; expensive multimodal agents burn their entire rate limit reading 50% simulation/remote-sensing papers; missing station coordinates get filled with `0.0` (creating phantom ocean stations); or out-of-order ledger syncing marks valid staging CSVs as `failed`.

**litmine** packages an end-to-end engineering playbook as a modular **AI Agent Skill ([`SKILL.md`](SKILL.md))** with tested Python & Swift utilities linking [`paperget`](https://github.com/GISWLH/paperget), [`cacherun`](https://github.com/GISWLH/cacherun), and [`GISWLH/plotback`](https://github.com/GISWLH/plotback).

<table>
<tr>
<td width="33%" valign="top">

**📊 3-Layer Master Ledger**<br>
Separates universal workflow state, strict empty-when-missing coordinates (zero `0.0` allowed), and domain schemas (`evapo`, `do`, `groundwater`, `flux`).

</td>
<td width="33%" valign="top">

**⚡ 0-Token Prefilter + FN==0 Gate**<br>
Streaming PyMuPDF scan rejects off-domain articles at 0 LLM cost; confusion-matrix `--backtest` enforces `FN == 0` before any filter update ships.

</td>
<td width="33%" valign="top">

**🔎 Offline Scanned-PDF OCR**<br>
Never discard low-text scans or feed 30-page bitmaps to VLMs: route `needs_ocr_check` to local Apple Vision / RapidOCR, cache JSON, then re-screen.

</td>
</tr>
<tr>
<td valign="top">

**🎯 P1–P4 Carrier Triage**<br>
Splits verified papers into Open SI (`P1`), Table/Text (`P2`), 1D Curve (`P3` → Plotback), and fast-exit Unextractable (`P4`), cutting cost by >80%.

</td>
<td valign="top">

**🎨 Plotback 2× Visual Loop**<br>
Tight crop + 1st `read_file` check → `preflight` → `unmix` + legend masks (`R² >= 0.995`, occluded spans kept empty) → 2nd `read_file` comparison check.

</td>
<td valign="top">

**🔐 Serial Conservation Check**<br>
Strict `qc_* -> sync_* -> qc_* --audit-final` order enforces `quarantined == 0` and `downloaded == studied + not_studied`.

</td>
</tr>
</table>

---

## Quick Start

```bash
git clone https://github.com/GISWLH/litmine.git && cd litmine
python3 -m venv .venv && source .venv/bin/activate
python -m pip install pytest pymupdf pillow matplotlib

# 1. Run core tests (3-layer ledger, empty-coord guard, FN==0 backtest, conservation law)
python -m pytest -v

# 2. (macOS) Compile native 0-token Apple Vision offline OCR binary
swiftc -O scripts/vision_ocr.swift -o scripts/vision_ocr
```

Install as an **AI Agent Skill**:

```bash
git clone https://github.com/GISWLH/litmine.git ~/.claude/skills/litmine   # Claude Code
git clone https://github.com/GISWLH/litmine.git ~/.codex/skills/litmine    # Codex
git clone https://github.com/GISWLH/litmine.git ~/.agents/skills/litmine   # Universal Agents
```

---

## End-to-End Pipeline Map

```mermaid
flowchart LR
    SA["Stage A<br/>Verified PDFs via paperget"] --> S0A["Stage 0-A<br/>0-Token Text Prefilter"]
    S0A -- "Low-text scan" --> S0B["Stage 0-B<br/>Apple Vision / RapidOCR"]
    S0B --> S0A
    S0A --> S1["Stage 1<br/>Fast Text-Only Triage (<=8 turns)"]
    S1 -- "no / existing_station / P4" --> CK
    S1 -- "yes (P1 / P2 / P3)" --> S2["Stage 2<br/>1-PDF Sub-Agent Extraction<br/>(P3 via GISWLH/plotback)"]
    S2 --> CK["Stage 3 Serial Checkpoint<br/>qc -> sync -> --audit-final"]
    CK --> S4["Stage 4<br/>Batch Coordinate Resolution"]
```

<p align="center"><img src="assets/readme/pipeline_funnel.png" alt="Two-stage observation triage and P1-P4 routing yield on 1,000 papers" width="96%"></p>

---

## Module-by-Module Usage

### 1. Three-Layer Master Ledger ([`ledger-schema.md`](references/ledger-schema.md))
`Result/doi_list.csv` tracks progressive state transitions while `Result/review/manual_full_review.csv` acts as the single source of truth across three layers:
1. **Universal Layer**: `pdf_status`, `keyword_screen_status`, `is_valid`, `data_type`, `triage_priority` (`P1`–`P4`), `figure_or_table`, `target_extract_pages`, `extraction_status`, `output_csv`.
2. **Coordinate Layer (Zero-Placeholder Red Line)**: `latitude`, `longitude`, `coord_status`. Whenever coordinates are unreliable or missing, keep them **strictly empty `""`** and name files `unknown_longitude_unknown_latitude_{doi}[_{station_id}].csv` for Stage 4 batch resolution — never write `0` or `0.0`.
3. **Domain Extension Layer**: e.g., `evapo` (`pan_type` such as `Class_A`/`E601`/`D20`/`GGI3000`, `installation_type`, `wire_mesh_screen`), `do` (`water_body_type`, `sample_depth_m`, `analytical_method`), `groundwater` (`well_type`, `measurement_datum`).

### 2. Two-Substep Screening & Offline OCR ([`scripts/prefilter_template.py`](scripts/prefilter_template.py) · [`scripts/vision_ocr.swift`](scripts/vision_ocr.swift))
- **Substep 1 (Observation Early-Stop)**: PyMuPDF streaming scan + `<= 6–8`-turn text-only Pass 1 filter drops pure remote-sensing/reanalysis products (GRACE/GLDAS/ERA5/MODIS), empirical formulas (Penman PET), numerical/ML simulations, and lab microcosms.
- **Substep 2 (Offline OCR Rescue)**: Any PDF with `< 200` total chars (or `< 500` opening chars) gets `needs_ocr_check`, runs offline `vision_ocr` (macOS) or `rapidocr-onnxruntime` (Linux/Windows), caches page JSON, marks `ocr_done`, and re-enters Substep 1.

### 3. Plotback 5-Step Curve Loop ([`plotback-extraction-loop.md`](references/plotback-extraction-loop.md))
All `P3_1d_curve_figure` charts route through **[GISWLH/plotback](https://github.com/GISWLH/plotback)**:
1. `render-figure` + **1st `read_file`** visual inspection of raw panel, units, and colors;
2. `preflight` (~1 s) gate;
3. `suggest-anchors` (`R² >= 0.995`) + legend exclusion masks + **`colour_model="unmix"`** (**keep occluded intervals strictly empty**, never interpolate);
4. Emit long-table CSV (with `stem=` provenance) + Sugar image triplet (`_original`, `_recreated`, `_comparison`);
5. **2nd `read_file`** on `*_comparison.png` — on failure, clean and retry at most once without loosening gates.

### 4. Strict Serial Checkpoint ([`scripts/qc_checkpoint_template.py`](scripts/qc_checkpoint_template.py))
With zero active writers in `Result/staging/`, run in strict sequence:
1. `qc_*_outputs.py` (promote verified files from `staging/` to `Output/` & `Sugar/`, quarantine failures)
2. `sync_*_ledgers.py` (atomic write-back — **never run before `qc_*`**)
3. `qc_*_outputs.py --audit-final` (read-only assertion: `quarantined == 0` and **`downloaded == studied + not_studied`**)

---

## Case Studies & Tutorials

| Case | Scenario | Files | Guide |
| :--- | :--- | :--- | :--- |
| **Case 1** | 1978 scanned pan evaporation archive rescue + strict missing coords | [`sample_manual_full_review.csv`](examples/case1_evapo_ocr/sample_manual_full_review.csv) | [`examples/case1_evapo_ocr/`](examples/case1_evapo_ocr/README.md) |
| **Case 2** | 1,000-paper DO two-stage relay & P1–P4 triage (>80% compute cut) | 485 vs 515 filter breakdown | [`examples/case2_do_triage/`](examples/case2_do_triage/README.md) |
| **Case 3** | Plotback digitization, empty occluded rows & serial `qc -> sync -> --audit-final` | [`sample_output_longtable.csv`](examples/case3_plotback_checkpoint/sample_output_longtable.csv) | [`examples/case3_plotback_checkpoint/`](examples/case3_plotback_checkpoint/README.md) |

---

## Use as an AI Agent Skill

> Use `$litmine` to run the end-to-end extraction pipeline: run `prefilter_template.py` at 0 tokens, route low-text scans to offline `vision_ocr`, screen out non-observational papers early, digitize `P3` figures via Plotback with visual inspection and empty occluded spans, keep missing coordinates as `""` for Stage 4, and close out with strict serial `qc -> sync -> --audit-final`.

---

## The LitMine 4-Repo Stack

| Repo | Responsibility | Link |
| :--- | :--- | :--- |
| **`paperget`** | 3-stage DOI funnel, physical-NIC proxy bypass, publisher pacing, 5-layer PDF gate | [GISWLH/paperget](https://github.com/GISWLH/paperget) |
| **`litmine`** *(this repo)* | 3-layer master ledger, 0-token prefilter, offline OCR screening, Plotback loop & QC | [GISWLH/litmine](https://github.com/GISWLH/litmine) |
| **`cacherun`** | Resident-parent prefix caching (~93.7% hit, ~$0.007/paper), tiered caps & quota backoff | [GISWLH/cacherun](https://github.com/GISWLH/cacherun) |
| **`plotback`** | Legend-aware scientific curve digitization with occluded spans kept empty | [GISWLH/plotback](https://github.com/GISWLH/plotback) |

---

## Citation & License

```bibtex
@software{litmine_2026,
  author  = {GISWLH},
  title   = {litmine: End-to-End Scientific Literature Data Mining and Plotback Extraction Pipeline},
  version = {1.0.0},
  year    = {2026},
  url     = {https://github.com/GISWLH/litmine}
}
```

Released under the [MIT License](LICENSE). See [ledger-schema.md](references/ledger-schema.md) and [CITATION.cff](CITATION.cff).

<div align="center">

<a href="https://star-history.com/#GISWLH/litmine&Date"><img src="https://api.star-history.com/svg?repos=GISWLH/litmine&type=Date" alt="Star History Chart" width="540"></a>

<sub>If **litmine** helped you turn messy PDFs into audited scientific datasets, a ⭐ helps others discover it.</sub>

</div>
