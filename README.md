<div align="center">

<img src="assets/brand/banner.png" alt="litmine — PDFs in. Audited CSVs out." width="100%">

### 从学术 PDF 队列到可审计科学观测数据集：三层总表、离线 OCR、93.7% 缓存命中派发与 Plotback 闭环。

[![CI](https://github.com/GISWLH/litmine/actions/workflows/ci.yml/badge.svg)](https://github.com/GISWLH/litmine/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-142723)
![License](https://img.shields.io/badge/license-MIT-86efac)
[![Agent Skill](https://img.shields.io/badge/agent%20skill-Claude%20Code%20%7C%20Codex%20%7C%20OpenCode-0284c7)](SKILL.md)
[![Plotback](https://img.shields.io/badge/digitizer-GISWLH%2Fplotback-ec4899)](https://github.com/GISWLH/plotback)

**简体中文** · [English](README.en.md)

[快速开始](#快速开始) · [端到端阶段地图](#端到端阶段地图) · [省 Token 派发实测](#省-token-派发同一模型为何费用差-10-倍) · [模块用法详解](#模块用法详解) · [实战教学案例](#实战教学案例) · [全家桶生态](#科研文献挖掘全家桶)

</div>

---

把千篇乃至万篇科研 PDF 抽成干净、可复现的实测数据集，工程上往往同时卡在两条正交链路上：
1. **数据管线坑**：扫描老期刊被当成“零关键词”误杀、50% 纯模型/遥感文浪费精提算力、缺失坐标被填 `0.0`、先 `sync` 后 `qc` 误判产出失踪；
2. **Agent 派发坑**：用每篇 `-p --no-session` 冷启动循环 + `--max-turns 120` 跑同一款模型，跨篇 **0%** 缓存复用，日烧 **$50+ 并打爆周额度**；且漏判 `5-hour` / `weekly` 限额报错会白扣数百篇重试计数。

**litmine** 将**「三层总表 + 双步初筛 OCR + Plotback 提取闭环」**与**「常驻父会话共享前缀派发（~93.7% `cache_read`、~$0.007/篇）+ 零惩罚配额退避」**合二为一，打包为开箱即用的 **AI Agent 技能（[`SKILL.md`](SKILL.md)）+ 模板与守卫脚本库**。

<table>
<tr>
<td width="33%" valign="top">

**📊 三层唯一真相总表**<br>
规范通用流转层、严禁填 `0` 的经纬度坐标系层（留空交 Stage 4），以及 `evapo` / `do` / `groundwater` / `flux` 要素扩展层。

</td>
<td width="33%" valign="top">

**⚡ 0-Token 预筛 + 离线 OCR**<br>
PyMuPDF 预扫截断非目标（必过 `--backtest FN==0`），低文本扫描件自动进 `needs_ocr_check` 走本地 Apple Vision / RapidOCR。

</td>
<td width="33%" valign="top">

**🧠 常驻父会话 ~93.7% 缓存**<br>
父 Orchestrator 绝不读 PDF/图片；静态头 + 变量尾派生单篇子 Agent，实测 344 子会话命中 **3.10 亿 `cache_read`**（~$0.007/篇）。

</td>
</tr>
<tr>
<td valign="top">

**🎚️ 分级限轮次 + 写入隔离**<br>
子 Agent 仅写 `papers/` 与 `Result/staging/`；告别 `--max-turns 120`，按载体严格限轮次（初筛 `<=8` / `P2<=25` / `P3<=60`）。

</td>
<td valign="top">

**🛡️ 全正则配额护栏与退避**<br>
全覆盖 `5-hour`/`weekly`/`reached your .* limit`/`insufficient credits`/`429`；绝不扣论文次数，解析 `Resets in` 精准休眠。

</td>
<td valign="top">

**🎨 Plotback 闭环 + 串行终审**<br>
绑定 [GISWLH/plotback](https://github.com/GISWLH/plotback) 双重 `read_file` 审图（$R^2 \ge 0.995$，遮挡留空）；严格 `qc -> sync -> --audit-final` 守恒闭环。

</td>
</tr>
</table>

---

## 快速开始

```bash
git clone https://github.com/GISWLH/litmine.git && cd litmine
python3 -m venv .venv && source .venv/bin/activate
python -m pip install pytest pymupdf pillow matplotlib

# 1. 运行全部 17 项核心测试（总表/空坐标/OCR路由/守恒律 + 限额正则/前缀稳定性/分级轮次）
python -m pytest -v

# 2. (macOS) 编译原生 0-Token Apple Vision 离线 OCR 二进制
swiftc -O scripts/vision_ocr.swift -o scripts/vision_ocr

# 3. 赋予无人值守队列守护脚本执行权限
chmod +x scripts/supervise_queue.sh
```

作为 **AI Agent 技能** 安装（支持 Claude Code / Codex / OpenCode / Antigravity）：

```bash
git clone https://github.com/GISWLH/litmine.git ~/.claude/skills/litmine
git clone https://github.com/GISWLH/litmine.git ~/.codex/skills/litmine
git clone https://github.com/GISWLH/litmine.git ~/.agents/skills/litmine
```

---

## 端到端阶段地图

```mermaid
flowchart LR
    SA["Stage A<br/>paperget 下载校验 PDF"] --> S0A["Stage 0-A<br/>0-Token 全文预筛"]
    S0A -- "低文本扫描件" --> S0B["Stage 0-B<br/>Apple Vision / RapidOCR"]
    S0B --> S0A
    S0A --> S1["Stage 1<br/>轻量观测初筛 (<=8轮 · 禁渲图)"]
    S1 -- "no / existing / P4" --> CK
    S1 -- "yes (P1 / P2 / P3)" --> S2["Stage 2 · 常驻父会话派生子 Agent<br/>93.7% 缓存复用 · 仅写 staging/"]
    S2 --> CK["Stage 3 串行 Checkpoint<br/>qc -> sync -> --audit-final"]
    CK --> S4["Stage 4<br/>全库 coord_status != verified<br/>批量坐标补查"]
```

<p align="center"><img src="assets/readme/pipeline_funnel.png" alt="litmine 千篇实测挖掘两阶段筛除与 P1-P4 分流收益" width="96%"></p>

---

## 省 Token 派发：同一模型为何费用差 10 倍

<p align="center"><img src="assets/readme/cache_cost_comparison.png" alt="常驻父会话共享前缀 vs 冷启动循环实测缓存命中率与轮次上限对比" width="96%"></p>

| 对比维度 | 常驻父会话派发（`evapo-parent-run`） | 每篇 `-p --no-session` 冷启动（`do-coldstart-run`） |
| :--- | :--- | :--- |
| **派发架构** | **1 个常驻父会话**派生 **344 个单 PDF 子会话** | Python 循环每篇启动全新无状态 `command-code -p` 进程 |
| **缓存实测** | **`cache_read` 3.10 亿** / fresh 2,367 万（子会话 **~93.7% 命中**） | 跨篇 **0%** 缓存复用，且本地堆积 **3,800+ 孤立会话** |
| **单篇成本** | **~$0.007 / 篇** | **一天 $50+ / 打爆周额度**（叠加 120 轮与正则漏判） |

> **重要澄清**：`--no-session` 只是“不写本地会话文件”，不是省钱开关；去掉 `--no-session` 继续每篇 `-p` 冷启动仍然 **0%** 跨篇缓存复用。新 headless driver 上线前必须先拿 **5 篇**实测 `tokens_cache_read / (tokens_input + tokens_cache_read) >= 90%`。

---

## 模块用法详解

### 模块 1：三层统一总表架构（[`ledger-schema.md`](references/ledger-schema.md)）
以 `Result/doi_list.csv` 管流转状态、以 `Result/review/manual_full_review.csv` 作唯一真相源：
1. **通用流转与位置层**：`pdf_status`、`keyword_screen_status`、`is_valid`（`yes` / `no` / `existing_station`）、`data_type`、`triage_priority`（`P1`–`P4`）、`figure_or_table`、`target_extract_pages`、`extraction_status`、`output_csv`。
2. **坐标系专层（严禁填 `0` 红线）**：`latitude`、`longitude`、`coord_status`。无可靠经纬度时**必须严格留空 `""`** 并命名 `unknown_longitude_unknown_latitude_{doi}[_{station_id}].csv`，交由 Stage 4 批查。
3. **要素扩展层**：`evapo`（`pan_type`、`installation_type`、`wire_mesh_screen`）、`do`（`water_body_type`、`sample_depth_m`、`analytical_method`、`instrument_model`）、`groundwater`（`well_type`、`well_depth_m`、`measurement_datum`）、`flux`。

### 模块 2：两子步初筛与离线 OCR 救回（[`scripts/prefilter_template.py`](scripts/prefilter_template.py) · [`scripts/vision_ocr.swift`](scripts/vision_ocr.swift)）
- **子步一**：`prefilter_template.py` 0-Token 扫全文与图表页码（改规则前必过 `--backtest FN==0`）；结合 `<= 6–8` 轮轻量 AI 初筛踢除纯遥感产品（GRACE/GLDAS/ERA5/MODIS）、纯公式（Penman PET）、纯模型模拟及室内实验。
- **子步二**：文本 `< 200` 字符或前 3 页 `< 500` 字符的扫描件标记 `needs_ocr_check`，本地跑 `vision_ocr`（macOS）或 `rapidocr-onnxruntime` 缓存 JSON 改标 `ocr_done`，再回子步一。

### 模块 3：常驻父会话派发、模板与配额护栏（[`scripts/quota_guard.py`](scripts/quota_guard.py) · [`scripts/supervise_queue.sh`](scripts/supervise_queue.sh)）
- **写入隔离**：子 Agent 仅写 `papers/{doi_tok}.json` 与 `Result/staging/`；父会话绝不读 PDF/图片。
- **静态头 + 变量尾 + 分级轮次**：用 `check_prefix_stability()` 校验头部无时间戳/UUID；用 `turn_cap_for_carrier()` 分配 `Pass 1 <= 8`、`P2 <= 25`、`P1 <= 30`、`P3 <= 60`。
- **全覆盖配额退避**：`is_quota_error()` 覆盖 `5-hour` / `weekly` / `reached your .* limit` / `insufficient credits` / `429`，命中后**不扣重试次数、不写假失败**，调用 `parse_quota_reset_s()` 写入 `logs/quota_until` 由 `supervise_queue.sh` 精准睡到窗口恢复（或 `30m→1h→2h→4h` 退避）。
- **即插模板**：[`orchestrator_prompt.md`](templates/orchestrator_prompt.md) · [`subagent_prompt.md`](templates/subagent_prompt.md) · [`driver_checklist.md`](templates/driver_checklist.md)。

### 模块 4：Plotback 闭环与串行 Checkpoint（[`plotback-extraction-loop.md`](references/plotback-extraction-loop.md) · [`scripts/qc_checkpoint_template.py`](scripts/qc_checkpoint_template.py)）
- **P3 曲线提取（[GISWLH/plotback](https://github.com/GISWLH/plotback)）**：`render-figure` + **第 1 次 `read_file` 看原图** → `preflight` → `suggest-anchors`（$R^2 \ge 0.995$）+ 图例遮罩 + **`colour_model="unmix"`**（**遮挡区间留空，严禁插值**）→ CSV（`stem=` 溯源）+ Sugar 三联图 → **第 2 次 `read_file` 核验 `*_comparison.png`**。
- **Stage 3 严格串行**：`qc_*_outputs.py`（验收搬移） → `sync_*_ledgers.py`（回写总表，严禁先于 `qc`） → `qc_*_outputs.py --audit-final`（断言 `quarantined == 0` 且 `downloaded == studied + not_studied`）。

---

## 实战教学案例

| 案例 | 主题与痛点 | 核心示例文件 | 教程入口 |
| :--- | :--- | :--- | :--- |
| **Case 1** | 1978 年纯扫描蒸发皿老论文被零文本误杀 & 空坐标治理 | [`sample_manual_full_review.csv`](examples/case1_evapo_ocr/sample_manual_full_review.csv) | [`examples/case1_evapo_ocr/`](examples/case1_evapo_ocr/README.md) |
| **Case 2** | 1,000 篇溶解氧文献两阶段接力筛选与 P1–P4 分流 | 485 vs 515 早停分流剖析 | [`examples/case2_do_triage/`](examples/case2_do_triage/README.md) |
| **Case 3** | Plotback 曲线提取、被图例遮挡行留空与串行 Checkpoint | [`sample_output_longtable.csv`](examples/case3_plotback_checkpoint/sample_output_longtable.csv) | [`examples/case3_plotback_checkpoint/`](examples/case3_plotback_checkpoint/README.md) |
| **Case 4** | 常驻父会话 93.7% 缓存（~$0.007/篇）vs `-p --no-session` 日烧 $50+ 复盘 | `quota_guard` 前缀与轮次验证 | [`examples/case4_resident_parent_cache/`](examples/case4_resident_parent_cache/README.md) |
| **Case 5** | 全覆盖 `5-hour`/`weekly` 配额正则与 `supervise_queue.sh` 无人值守 | `Resets in` 解析与优雅停机 | [`examples/case5_quota_backoff/`](examples/case5_quota_backoff/README.md) |

---

## 在 AI Agent 中使用

> 用 `$litmine` 启动文献提取闭环：由常驻父会话并发派发 4–8 个写入隔离的子 Agent（父绝不读 PDF/PNG，保持静态前缀置顶、DOI/路径/scan_summary 置底）；先运行 `prefilter_template.py` 并把低文本扫描件路由到 `vision_ocr`；初筛限 8 轮、P2 限 25 轮、P3 限 60 轮并强制用 Plotback 两次核图与遮挡留空；遇限额走 `quota_guard.py` 无惩罚退避；收尾严格执行 `qc -> sync -> --audit-final`。

---

## 科研文献挖掘全家桶

| 模块仓库 | 核心职责 | 入口 |
| :--- | :--- | :--- |
| **`paperget`** | DOI 总表三段式漏斗、物理网卡直连隔离、出版社节奏、5 重 PDF 校验 | [GISWLH/paperget](https://github.com/GISWLH/paperget) |
| **`litmine`** *(本仓库)* | 3 层统一总表、0-Token 预筛与离线 OCR、93.7% 缓存子 Agent 派发与配额护栏、Plotback 闭环与守恒终审 | [GISWLH/litmine](https://github.com/GISWLH/litmine) |
| **`plotback`** | 论文曲线高保真数字化、精细图例遮罩、遮挡留空与像素级对比证据 | [GISWLH/plotback](https://github.com/GISWLH/plotback) |

---

## 引用与许可

```bibtex
@software{litmine_2026,
  author  = {GISWLH},
  title   = {litmine: Unified Scientific Literature Mining Pipeline and Prefix-Cached Sub-Agent Dispatch},
  version = {1.1.0},
  year    = {2026},
  url     = {https://github.com/GISWLH/litmine}
}
```

采用 [MIT License](LICENSE) 开源。[总表字段规范](references/ledger-schema.md) · [派发成本复盘](references/cost-postmortem.md) · [CITATION.cff](CITATION.cff)

<div align="center">

<a href="https://star-history.com/#GISWLH/litmine&Date"><img src="https://api.star-history.com/svg?repos=GISWLH/litmine&type=Date" alt="Star History Chart" width="540"></a>

<sub>如果 **litmine** 帮你省下了 90% 的提取预算并建起可审计数据集，欢迎点一颗 ⭐ 支持！</sub>

</div>
