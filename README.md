<div align="center">

<img src="assets/brand/banner.png" alt="litmine — PDFs in. Audited CSVs out." width="100%">

### 从学术 PDF 队列到可审计科学观测数据库：三层总表治理、0-Token 预筛、离线 OCR 与 Plotback 数字化闭环。

[![CI](https://github.com/GISWLH/litmine/actions/workflows/ci.yml/badge.svg)](https://github.com/GISWLH/litmine/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-142723)
![License](https://img.shields.io/badge/license-MIT-86efac)
[![Agent Skill](https://img.shields.io/badge/agent%20skill-Claude%20Code%20%7C%20Codex-0284c7)](SKILL.md)
[![Plotback](https://img.shields.io/badge/digitizer-GISWLH%2Fplotback-ec4899)](https://github.com/GISWLH/plotback)

**简体中文** · [English](README.en.md)

[快速开始](#快速开始) · [端到端阶段地图](#端到端阶段地图) · [模块用法详解](#模块用法详解) · [实战教学案例](#实战教学案例) · [Agent 技能接入](#在-ai-agent-中使用) · [全家桶生态](#科研文献挖掘全家桶)

</div>

---

把文献里的实测数据抽出变成科研数据集，最容易踩的坑是**“一刀切”**：把 1978 年纯扫描老期刊当成无关键词直接丢掉、让昂贵多模态大模型逐页通读 50% 的纯模型/遥感水文文章、用 `0.0` 占位缺失经纬度污染全球分布图、或者先同步总表再跑 QC 导致 `extraction_status` 大面积错标 `failed`。

**litmine** 将千篇至万篇级实测文献挖掘的一条龙工程规范浓缩为 **AI Agent 技能（[`SKILL.md`](SKILL.md)）+ 可运行模板脚本**，端到端串联三层总表、双步初筛、本地 Apple Vision 离线 OCR、[`GISWLH/plotback`](https://github.com/GISWLH/plotback) 曲线追踪与零信任终审守恒。

<table>
<tr>
<td width="33%" valign="top">

**📊 三层唯一真相总表**<br>
统一规范通用流转层、严禁填 `0` 的经纬度坐标系层、以及 `evapo` / `do` / `groundwater` / `flux` 要素扩展层。

</td>
<td width="33%" valign="top">

**⚡ 0-Token 预筛 + FN==0 回测**<br>
PyMuPDF 流式预扫直接拦截跨学科非目标文献（0 模型开销），修改规则前必跑混淆矩阵回测确保零漏检。

</td>
<td width="33%" valign="top">

**🔎 扫描件本地离线 OCR**<br>
低文本扫描 PDF 严禁丢弃或喂大模型人肉看图：自动标记 `needs_ocr_check`，本地 Apple Vision / RapidOCR 落盘缓存再筛。

</td>
</tr>
<tr>
<td valign="top">

**🎯 P1–P4 载体精准分流**<br>
开放 SI 仓库直采（P1）、表格/正文换算（P2）、1D 曲线进 Plotback（P3）、不可提取图件快退（P4），算力压降 >80%。

</td>
<td valign="top">

**🎨 绑定 Plotback 双重视觉核验**<br>
`render-figure` + 首次 `read_file` 看原图 → `preflight` → `unmix` 遮罩追踪（$R^2 \ge 0.995$，遮挡留空）→ 二次核对对比图。

</td>
<td valign="top">

**🔐 串行 Checkpoint 守恒律**<br>
严格先 `qc_*` → 再 `sync_*` → 最后 `--audit-final`，强制断言 `quarantined == 0` 且 `downloaded == studied + not_studied`。

</td>
</tr>
</table>

---

## 快速开始

```bash
git clone https://github.com/GISWLH/litmine.git && cd litmine
python3 -m venv .venv && source .venv/bin/activate
python -m pip install pytest pymupdf pillow matplotlib

# 1. 运行核心测试（三层总表校验、严禁 0 坐标红线、FN==0 回测、守恒律终审）
python -m pytest -v

# 2. (macOS) 一键编译原生 0-Token Apple Vision 离线 OCR 二进制
swiftc -O scripts/vision_ocr.swift -o scripts/vision_ocr
```

作为 **AI Agent 技能** 安装：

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
    S0A --> S1["Stage 1<br/>轻量 AI 观测初筛 (<=8轮)"]
    S1 -- "no / existing_station / P4" --> CK
    S1 -- "yes (P1 / P2 / P3)" --> S2["Stage 2<br/>1 篇 1 子 Agent 靶向提取<br/>(P3 走 GISWLH/plotback)"]
    S2 --> CK["Stage 3 串行 Checkpoint<br/>qc -> sync -> --audit-final"]
    CK --> S4["Stage 4<br/>全库 coord_status != verified<br/>批量坐标补查"]
```

<p align="center"><img src="assets/readme/pipeline_funnel.png" alt="litmine 千篇实测挖掘两阶段筛除与 P1-P4 分流收益" width="96%"></p>

---

## 模块用法详解

### 模块 1：三层统一总表架构（[`ledger-schema.md`](references/ledger-schema.md)）
以 `Result/doi_list.csv` 管流转状态、以 `Result/review/manual_full_review.csv` 作唯一真相源：
1. **通用流转与数据位置层**：`pdf_status`、`keyword_screen_status`、`is_valid`（`yes` / `no` / `existing_station`）、`data_type`、`triage_priority`（`P1`–`P4`）、`figure_or_table`、`target_extract_pages`、`extraction_status`、`output_csv`。
2. **坐标系专层（严禁填 `0` 红线）**：`latitude`、`longitude`、`coord_status`。无可靠经纬度时**必须严格留空 `""`** 并命名 `unknown_longitude_unknown_latitude_{doi}[_{station_id}].csv`，集中交由 Stage 4 处理。
3. **要素扩展层**：
   - **`evapo`**：`pan_type`（`Class_A`/`E601`/`D20`/`GGI3000`/`Tank_20m2`/`Symons`/`Colorado`/`Floating`/`Piche`）、`installation_type`、`wire_mesh_screen`；
   - **`do`**：`water_body_type`、`sample_depth_m`、`analytical_method`、`instrument_model`；
   - **`groundwater`**：`well_type`、`aquifer_type`、`well_depth_m`、`measurement_datum`。

### 模块 2：两子步初筛与离线 OCR 救回（[`scripts/prefilter_template.py`](scripts/prefilter_template.py) · [`scripts/vision_ocr.swift`](scripts/vision_ocr.swift)）
- **子步一**：`prefilter_template.py` 用 0 Token 流式扫描全文与图表页码，结合 `<= 6–8` 轮轻量初筛早停踢除纯遥感产品（GRACE/GLDAS/ERA5/MODIS）、纯公式（Penman PET）、纯数值/ML 模拟及室内台架实验。
- **子步二**：文本层 `< 200` 字符或前 3 页 `< 500` 字符的扫描件标记 `needs_ocr_check`，本机批跑 `vision_ocr`（或跨平台 `rapidocr-onnxruntime`）写入 `ocr_cache/` 后改标 `ocr_done`，再回子步一筛选。

### 模块 3：Plotback 曲线数字化 5 步闭环（[`plotback-extraction-loop.md`](references/plotback-extraction-loop.md)）
所有 `P3_1d_curve_figure` 强制基于 **[GISWLH/plotback](https://github.com/GISWLH/plotback)** 执行：
1. `render-figure` 紧贴裁图 + **第 1 次 `read_file` 看原图**；
2. `preflight` 快速预检；
3. `suggest-anchors` 标定（**$R^2 \ge 0.995$**）+ 精细图例排除遮罩 + **`colour_model="unmix"`** 追踪（**遮挡区间如实留空，严禁插值**）；
4. 写入长表 CSV（保留 `stem=` 与版本溯源）及 Sugar 三联图；
5. **第 2 次 `read_file` 亲眼核验 `*_comparison.png`**；异常即清错重试最多 1 次，绝不放宽校验门禁。

### 模块 4：串行 Checkpoint 与守恒终审（[`scripts/qc_checkpoint_template.py`](scripts/qc_checkpoint_template.py)）
父会话必须在无子 Agent 写入 `Result/staging/` 时严格串行：
1. `qc_*_outputs.py`（零信任验收与搬移进 `Result/Output/` & `Result/Sugar/`）
2. `sync_*_ledgers.py`（原子回写总表与清单——**严禁先于 `qc` 执行**）
3. `qc_*_outputs.py --audit-final`（断言 `quarantined == 0` 与 **`downloaded == studied + not_studied`**）

---

## 实战教学案例

| 案例 | 场景与痛点 | 核心示例文件 | 教程入口 |
| :--- | :--- | :--- | :--- |
| **Case 1** | 1978 年纯扫描蒸发皿老论文被零文本误杀 & 缺失坐标治理 | [`sample_manual_full_review.csv`](examples/case1_evapo_ocr/sample_manual_full_review.csv) | [`examples/case1_evapo_ocr/`](examples/case1_evapo_ocr/README.md) |
| **Case 2** | 1,000 篇溶解氧文献两阶段接力筛选与 P1–P4 分流压降 80% 算力 | 485 vs 515 早停分流剖析 | [`examples/case2_do_triage/`](examples/case2_do_triage/README.md) |
| **Case 3** | Plotback 曲线提取、被图例遮挡行留空与串行 `qc -> sync -> --audit-final` | [`sample_output_longtable.csv`](examples/case3_plotback_checkpoint/sample_output_longtable.csv) | [`examples/case3_plotback_checkpoint/`](examples/case3_plotback_checkpoint/README.md) |

---

## 在 AI Agent 中使用

> 用 `$litmine` 启动文献提取闭环：先运行 `prefilter_template.py` 做 0-Token 预扫并把低文本扫描件路由到 `vision_ocr`，通过两子步筛出真实原位观测，曲线图调用 Plotback（遮挡留空且 $R^2 \ge 0.995$），无坐标论文留空交 Stage 4，最后按 `qc -> sync -> --audit-final` 串行闭环。

---

## 科研文献挖掘全家桶

| 模块仓库 | 核心职责 | 入口 |
| :--- | :--- | :--- |
| **`paperget`** | DOI 总表三段式漏斗、物理网卡直连隔离、出版社节奏、5 重 PDF 校验 | [GISWLH/paperget](https://github.com/GISWLH/paperget) |
| **`litmine`** *(本仓库)* | 3 层统一总表、0-Token 预筛、离线 OCR 双步筛选、Plotback 闭环与终审 | [GISWLH/litmine](https://github.com/GISWLH/litmine) |
| **`cacherun`** | 常驻父会话共享前缀（~93.7% 缓存命中，~$0.007/篇）、分级限轮次与配额退避 | [GISWLH/cacherun](https://github.com/GISWLH/cacherun) |
| **`plotback`** | 论文曲线高保真数字化、精细图例遮罩、遮挡留空与像素级对比证据 | [GISWLH/plotback](https://github.com/GISWLH/plotback) |

---

## 引用与许可

```bibtex
@software{litmine_2026,
  author  = {GISWLH},
  title   = {litmine: End-to-End Scientific Literature Data Mining and Plotback Extraction Pipeline},
  version = {1.0.0},
  year    = {2026},
  url     = {https://github.com/GISWLH/litmine}
}
```

采用 [MIT License](LICENSE) 开源。[总表字段规范](references/ledger-schema.md) · [CITATION.cff](CITATION.cff)

<div align="center">

<a href="https://star-history.com/#GISWLH/litmine&Date"><img src="https://api.star-history.com/svg?repos=GISWLH/litmine&type=Date" alt="Star History Chart" width="540"></a>

<sub>如果 **litmine** 帮你从千篇 PDF 里建起干净可审计的数据集，欢迎点一颗 ⭐ 支持！</sub>

</div>
