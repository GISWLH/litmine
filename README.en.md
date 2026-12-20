<div align="center">

<img src="assets/brand/banner.png" alt="litmine — PDFs in. Audited CSVs out." width="100%">

### From raw PDFs to audited scientific datasets: 3-layer master ledgers, Mac-native `vision_ocr` two-branch screening, 93.7%-cached dispatch, and Plotback digitization.

[![CI](https://github.com/GISWLH/litmine/actions/workflows/ci.yml/badge.svg)](https://github.com/GISWLH/litmine/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-142723)
![License](https://img.shields.io/badge/license-MIT-86efac)
[![Agent Skill](https://img.shields.io/badge/agent%20skill-Claude%20Code%20%7C%20Codex%20%7C%20OpenCode-0284c7)](SKILL.md)
[![Plotback](https://img.shields.io/badge/digitizer-GISWLH%2Fplotback-ec4899)](https://github.com/GISWLH/plotback)

[简体中文](README.md) · **English**

[Quick Start](#quick-start) · [Pipeline Map](#end-to-end-pipeline-map) · [10x Token Savings](#prefix-cached-dispatch-why-costs-differ-10x) · [Module Guide](#module-by-module-usage) · [Case Studies](#case-studies--tutorials) · [Stack](#the-litmine-3-repo-stack)

<table>
  <tr>
    <td align="center" width="200"><a href="https://github.com/GISWLH/paperget"><img src="https://raw.githubusercontent.com/GISWLH/paperget/main/assets/brand/logo-compact.png" width="44" height="44" alt=""><br><b>paperget</b></a><br><sub>Fetch and verify PDFs</sub></td>
    <td align="center" width="200"><img src="assets/brand/logo-compact.png" width="44" height="44" alt=""><br><b>litmine</b><br><sub>Extract data from papers</sub></td>
    <td align="center" width="200"><a href="https://github.com/GISWLH/plotback"><img src="https://raw.githubusercontent.com/GISWLH/plotback/main/assets/brand/logo-compact.png" width="44" height="44" alt=""><br><b>plotback</b></a><br><sub>Digitize curves</sub></td>
  </tr>
</table>

</div>

---

Scaling observational literature mining to thousands of PDFs routinely hits two coupled bottlenecks:
1. **Pipeline Integrity**: Legacy scanned journals get thrown away for zero keyword hits; multimodal models burn rate limits reading 50% simulation/remote-sensing papers; missing coordinates get padded with `0.0`; or out-of-order ledger syncing flags staging CSVs as `failed`.
2. **Dispatch Token Burn**: Looping cold-start `-p --no-session` processes across 1,000 PDFs with blanket `--max-turns 120` achieves **0%** cross-paper prefix reuse, burning **$50+/day** and exhausting weekly quotas on the exact same model that runs at **~$0.007/paper** from a resident parent orchestrator (**~93.7% `cache_read`**).

**litmine** unifies the complete **extraction pipeline** and **token-saving sub-agent dispatch & quota guard** into a single cohesive **AI Agent Skill ([`SKILL.md`](SKILL.md))** plus tested Python/Swift/Bash tooling.

<table>
<tr>
<td width="33%" valign="top">

**📊 3-Layer Master Ledger**<br>
Universal workflow state, strict empty-when-missing coordinates (never `0.0`), and domain schemas (`evapo`, `do`, `groundwater`, `flux`).

</td>
<td width="33%" valign="top">

**⚡ Text/Image Split + Mac `vision_ocr`**<br>
Splits text-layer vs image-only PDFs: scripts screen text PDFs (`FN==0`); image PDFs run Mac-native `vision_ocr` (`VNRecognizeTextRequest` `.accurate` on Neural Engine, zero download/network), re-screen, then merge before per-PDF agents.

</td>
<td width="33%" valign="top">

**🧠 Resident-Parent ~93.7% Cache**<br>
Parent stays blind to PDFs/PNGs; static-top / variable-bottom prompts across 344 child sessions hit **310M `cache_read`** (~$0.007/paper).

</td>
</tr>
<tr>
<td valign="top">

**🎚️ Tiered Turn Caps & Isolation**<br>
Workers write only to `papers/` & `Result/staging/`; replace `--max-turns 120` with Pass 1 `<=8`, P2 `<=25`, P1 `<=30`, P3 `<=60`.

</td>
<td valign="top">

**🛡️ Full Quota Guard & Backoff**<br>
Catches `5-hour`, `weekly`, `reached your .* limit`, `insufficient credits`, and `429` without penalizing paper attempts or tripping stalls.

</td>
<td valign="top">

**🎨 Plotback + Serial Conservation**<br>
2× visual inspection on [GISWLH/plotback](https://github.com/GISWLH/plotback) (`R² >= 0.995`, empty occluded spans) and strict `qc -> sync -> --audit-final`.

</td>
</tr>
</table>

---

## Quick Start

```bash
git clone https://github.com/GISWLH/litmine.git && cd litmine
python3 -m venv .venv && source .venv/bin/activate
python -m pip install pytest pymupdf pillow matplotlib

# 1. Run all 18 unit tests (ledger/coords/two-branch merge/conservation + quota regex/prefix/turn caps)
python -m pytest -v

# 2. Compile Mac-native Apple Silicon vision_ocr (zero model downloads, zero network, Neural Engine)
swiftc -O scripts/vision_ocr.swift -o scripts/vision_ocr

# 3. Enable unattended queue supervisor
chmod +x scripts/supervise_queue.sh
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
    SA["Stage A<br/>Verified PDFs via paperget"] --> SP{"Step 1 · Split Text vs Image-Only PDFs<br/>(0-Token PyMuPDF)"}
    SP -- "Branch A · Text PDFs" --> KA["Python Keyword Scan<br/>Across All Text PDFs"]
    SP -- "Branch B · Image-Only PDFs" --> OCR["Mac-Native vision_ocr<br/>VNRecognizeTextRequest .accurate<br/>Neural Engine (Zero Network)"]
    OCR --> KB["Same Keyword Screen<br/>on OCR Output"]
    KA & KB --> MG["Merge Final Screening Queue<br/>(+ Light Pass 1 Check)"]
    MG -- "is_valid=yes (P1 / P2 / P3)" --> S2["Stage 2 · Per-PDF Sub-Agents<br/>~93.7% Cache Hit · Plotback"]
    MG -- "no / existing / P4" --> CK
    S2 --> CK["Stage 3 Serial Checkpoint<br/>qc -> sync -> --audit-final"]
    CK --> S4["Stage 4<br/>Batch Coordinate Resolution"]
```

<p align="center"><img src="assets/readme/pipeline_funnel.png" alt="Two-stage observation triage and P1-P4 routing yield on 1,000 papers" width="96%"></p>

---

## Prefix-Cached Dispatch: Why Costs Differ 10x

<p align="center"><img src="assets/readme/cache_cost_comparison.png" alt="Measured prompt cache hit rate and turn caps: resident parent vs cold-start loop" width="96%"></p>

| Dimension | Resident Parent (`evapo-parent-run`) | Cold-Start `-p --no-session` (`do-coldstart-run`) |
| :--- | :--- | :--- |
| **Dispatch Pattern** | **1 resident parent** spawning **344 per-PDF child sessions** | Python loop spawning fresh `command-code -p` per PDF |
| **Measured Cache** | **310M `cache_read`** / 23.67M fresh input (**~93.7% hit**) | **0%** cross-paper reuse + **3,800+ orphaned session files** |
| **Unit Cost** | **~$0.007 / paper** | **$50+/day burn** & weekly limit exhaustion |

> **Key Clarification**: `--no-session` only skips persisting local session files — it is NOT a cost-saving switch. Dropping `--no-session` from a cold-start `-p` loop still delivers **0%** prefix cache reuse. Any headless CLI must pass a **5-paper pilot** (`>= 90%` cache hit) before scaling.

---

## Module-by-Module Usage

### 1. Three-Layer Master Ledger ([`ledger-schema.md`](references/ledger-schema.md))
`Result/doi_list.csv` enforces progressive stage dependencies while `Result/review/manual_full_review.csv` acts as the single source of truth across Universal state, Strict Coordinate governance (empty `""` for missing coords — never `0`/`0.0`), and Domain extensions (`evapo`, `do`, `groundwater`, `flux`).

### 2. Two-Branch Pre-Screening & Mac-Native `vision_ocr` ([`scripts/prefilter_template.py`](scripts/prefilter_template.py) · [`scripts/vision_ocr.swift`](scripts/vision_ocr.swift))
- **Split First**: Separate text-layer PDFs from image-only scans via `is_image_only_pdf_pages()`.
- **Branch A (Text PDFs)**: Run keyword pre-screening across all text-layer PDFs (`--backtest` enforces `FN == 0`).
- **Branch B (Image-Only PDFs)**: Must run **locally on Mac** via `scripts/vision_ocr` (compiled from `scripts/vision_ocr.swift`): invokes macOS built-in **`VNRecognizeTextRequest` (`.accurate`)** directly on the **Apple Silicon Neural Engine** with **zero model downloads and zero network access**, writing line-level text + confidence + bounding box JSON to stdout; parse with `parse_vision_ocr_stdout()`, cache, and run the same keyword pre-screen.
- **Merge Before Sub-Agents**: `merge_screening_branches()` produces the unified final triage queue (+ `<= 6–8`-turn text-only Pass 1 filter) before dispatching 1 isolated sub-agent per paper.

### 3. Resident-Parent Dispatch, Templates & Quota Guard ([`scripts/quota_guard.py`](scripts/quota_guard.py) · [`scripts/supervise_queue.sh`](scripts/supervise_queue.sh))
- **Static Prefix + Tiered Caps**: Enforce byte-identical prompt headers via `check_prefix_stability()` and assign bounded limits via `turn_cap_for_carrier()` (`8 / 25 / 30 / 60`).
- **Zero-Penalty Quota Backoff**: `is_quota_error()` + `parse_quota_reset_s()` handles `5-hour`, `weekly`, `reached your .* limit`, `insufficient credits`, and `429` without burning paper retries; `supervise_queue.sh` sleeps until reset (`logs/quota_until`) or backs off `30m -> 1h -> 2h -> 4h`.
- **Copy-Paste Templates**: [`orchestrator_prompt.md`](templates/orchestrator_prompt.md) · [`subagent_prompt.md`](templates/subagent_prompt.md) · [`driver_checklist.md`](templates/driver_checklist.md).

### 4. Plotback Digitization & Serial Checkpoint ([`plotback-extraction-loop.md`](references/plotback-extraction-loop.md) · [`scripts/qc_checkpoint_template.py`](scripts/qc_checkpoint_template.py))
- **`P3_1d_curve_figure` via [GISWLH/plotback](https://github.com/GISWLH/plotback)**: `render-figure` + **1st `read_file`** → `preflight` → `suggest-anchors` (`R² >= 0.995`) + legend masks + `colour_model="unmix"` (**keep occluded intervals empty**) → CSV (`stem=`) + Sugar triplet → **2nd `read_file`** on `*_comparison.png`.
- **Stage 3 Serial Order**: Strictly `qc_*_outputs.py` → `sync_*_ledgers.py` → `qc_*_outputs.py --audit-final` (`quarantined == 0` and `downloaded == studied + not_studied`).

---

## Case Studies & Tutorials

| Case | Scenario | Files | Guide |
| :--- | :--- | :--- | :--- |
| **Case 1** | 1978 scanned pan evaporation archive rescue + strict missing coords | [`sample_manual_full_review.csv`](examples/case1_evapo_ocr/sample_manual_full_review.csv) | [`examples/case1_evapo_ocr/`](examples/case1_evapo_ocr/README.md) |
| **Case 2** | 1,000-paper DO two-stage relay & P1–P4 triage (>80% compute cut) | 485 vs 515 filter breakdown | [`examples/case2_do_triage/`](examples/case2_do_triage/README.md) |
| **Case 3** | Plotback digitization, empty occluded rows & serial `qc -> sync -> --audit-final` | [`sample_output_longtable.csv`](examples/case3_plotback_checkpoint/sample_output_longtable.csv) | [`examples/case3_plotback_checkpoint/`](examples/case3_plotback_checkpoint/README.md) |
| **Case 4** | 344-child resident parent hitting 93.7% cache read vs `-p --no-session` burn | Prefix & turn-cap checks | [`examples/case4_resident_parent_cache/`](examples/case4_resident_parent_cache/README.md) |
| **Case 5** | Unattended `5-hour`/`weekly` quota backoff via `quota_guard.py` + `supervise_queue.sh` | `Resets in` parsing & stop file | [`examples/case5_quota_backoff/`](examples/case5_quota_backoff/README.md) |

---

## Use as an AI Agent Skill

> Follow `$litmine` for this extraction queue: first run `prefilter_template.py` to split text PDFs (keyword script) from image-only PDFs (Mac-native `vision_ocr` on Neural Engine -> keyword script) and merge the final screening queue; then orchestrate batches of 4–8 write-isolated per-PDF sub-agents from a resident parent (parent never reads PDFs/PNGs; static top / variable bottom prompts); enforce tiered turn caps (`8 / 25 / 60`) and Plotback 2× visual checks with empty occluded spans; sleep cleanly on quota errors via `quota_guard.py`; close with strict serial `qc -> sync -> --audit-final`.

---

## The LitMine 3-Repo Stack

| Repo | Responsibility | Link |
| :--- | :--- | :--- |
| **`paperget`** | 3-stage DOI funnel, physical-NIC proxy bypass, publisher pacing, 5-layer PDF gate | [GISWLH/paperget](https://github.com/GISWLH/paperget) |
| **`litmine`** *(this repo)* | 3-layer ledger, text/image split + Mac `vision_ocr` merged screening, ~93.7%-cached dispatch & quota guard, Plotback loop & QC | [GISWLH/litmine](https://github.com/GISWLH/litmine) |
| **`plotback`** | Legend-aware scientific curve digitization with occluded spans kept empty | [GISWLH/plotback](https://github.com/GISWLH/plotback) |

---

## Citation & License

```bibtex
@software{litmine_2026,
  author  = {GISWLH},
  title   = {litmine: Unified Scientific Literature Mining Pipeline and Prefix-Cached Sub-Agent Dispatch},
  version = {1.1.0},
  year    = {2026},
  url     = {https://github.com/GISWLH/litmine}
}
```

Released under the [MIT License](LICENSE). See [ledger-schema.md](references/ledger-schema.md), [cost-postmortem.md](references/cost-postmortem.md), and [CITATION.cff](CITATION.cff).

<div align="center">

<a href="https://star-history.com/#GISWLH/litmine&Date"><img src="https://api.star-history.com/svg?repos=GISWLH/litmine&type=Date" alt="Star History Chart" width="540"></a>

<sub>If **litmine** cut your agent extraction bill by 10× and kept your ledgers spotless, a ⭐ helps others find it.</sub>

</div>
