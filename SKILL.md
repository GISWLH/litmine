---
name: litmine
description: >
  End-to-end scientific literature data mining pipeline: three-layer master ledger
  (Result/doi_list.csv & Result/review/manual_full_review.csv), strict empty coordinate
  governance, two-substep screening (0-token full-text scan + lightweight observation triage
  plus local offline Apple Vision / RapidOCR for scanned PDFs), Plotback (GISWLH/plotback)
  curve digitization with 2x visual checks, and serial zero-trust QC -> sync -> audit-final
  checkpointing.
---

# LitMine：科学文献观测数据挖掘一条龙规范

本技能定义**从已获取 PDF 队列到结构化观测 CSV 与总表闭环**的标准工程流水线。全家桶四套仓库职责分工如下：
- **DOI → PDF 获取与代理隔离**：[`paperget`](https://github.com/GISWLH/paperget)
- **文献总表、初筛 OCR 与提取闭环**：**`litmine`**（本技能）
- **单 PDF 子 Agent 省 Token 派发**：[`cacherun`](https://github.com/GISWLH/cacherun)
- **图表曲线数字化引擎（Plotback）**：[`GISWLH/plotback`](https://github.com/GISWLH/plotback)（CLI `digitizer` / `digitizer_core` v1.1+）
- **要素具体口径、单位与排除域**：对应子项目 `{subproject}/AGENTS.md`

---

## 一、端到端阶段地图

```text
Stage A   获取与校验 PDF（paperget 三段式批量漏斗）
  ↓
Stage 0-A 代码全文预扫（0 Token：目标词 + 观测词 + 负向排除域 + 图表页码；明显非目标直接 skip）
  ↓
Stage 0-B 扫描件本地离线 OCR（低文本 PDF 绝不丢弃，先本地跑完 OCR 落盘缓存再回 Stage 0-A/1）
  ↓
Stage 1   轻量观测初筛（Pass 1：短轮次、禁渲图，判“是否含真实原位观测”与载体分流 P1–P4）
  ↓
Stage 2   数值论文靶向提取（仅 is_valid=yes 且 P1/P2/P3，1 篇 PDF 1 个子 Agent，图件走 Plotback）
  ↓
Stage 3   父会话串行 Checkpoint（先 qc_* 验收搬移 → 再 sync_* 原子回写总表 → 最后 --audit-final）
  ↓
Stage 4   全库坐标批量补查（集中治理 coord_status != verified，禁止单篇猜坐标或填 0）
```

---

## 二、统一总表三层规范（Single Source of Truth）

所有文献的下载、筛选、扫描、提取与坐标状态必须在**总表**中统一建档管理（详见 [ledger-schema.md](references/ledger-schema.md)）：
- **流转索引表**：`Result/doi_list.csv`（严格递进依赖：未下载前下游列全空；非 `is_valid=yes` 不填提取状态）；
- **唯一真相源总表**：`Result/review/manual_full_review.csv`（汇总全部逐篇审查、载体位置、坐标与要素扩展字段）。

| 层级 | 核心字段 | 含义与填写红线 |
| :--- | :--- | :--- |
| **1. 通用流转与位置层** | `doi`, `title`, `pdf_status`, `pdf_path`, `sha256` | `doi` 小写规范化去重为主键；记录是否已下载校验 PDF |
| | `keyword_screen_status`, `is_valid` | `passed`/`rejected`/`needs_ocr_check`/`ocr_done`；是否含真实原位观测：`yes` / `no` / `existing_station` / `pending_review` |
| | `data_type`, `triage_priority` | 数据形态：`si_raw_file` / `table` / `text` / `figure` / `figure_and_table`；分流档位：`P1_open_si` / `P2_table_or_text` / `P3_1d_curve_figure` / `P4_unextractable_figure` |
| | `figure_or_table`, `target_extract_pages` | 数据在原文具体哪个表/哪张图、第几页（供 Stage 2 直奔目标页） |
| | `extraction_status`, `stage2_agent_status`, `output_csv`, `reviewer_notes` | 提取状态（`extracted`/`pending_extraction`/`failed`）、Stage 2 防重入标记、产物 CSV 路径、审阅证据 |
| **2. 坐标系与经纬度层** | `latitude`, `longitude`, `coord_status`, `coord_issue`, `coord_source` | 明确记录是否有经纬度；`coord_status` 取 `verified` / `missing` / `ambiguous` / `suspect` / `resolved_external`。<br>**红线：无可靠坐标时经纬度必须严格留空 `""`，绝对禁止填 `0`、`0.0` 或猜区域中心**，文件命名为 `unknown_longitude_unknown_latitude_{doi}[_{station_id}].csv` |
| **3. 要素特异扩展层** | 按 `{subproject}/AGENTS.md` 扩展 | • **`evapo`**：`pan_type`（具体皿型如 `Class_A`/`E601`/`D20`/`GGI3000`/`Tank_20m2`/`Symons`/`Colorado`/`Floating`/`Piche`）、`installation_type`（架空/埋入/浮动）、`wire_mesh_screen`（防鸟网）<br>• **`do`**：`water_body_type`、`sample_depth_m`、`analytical_method`、`instrument_model`<br>• **`groundwater`**：`well_type`、`aquifer_type`、`well_depth_m`、`measurement_datum`（严格区分埋深与海拔高程）<br>• **`flux`**：塔高、传感器型号、与中心化基线站网去重标记 |

---

## 三、初筛两子步：锁定“真实观测”早停 + 扫描件本地离线 OCR

为了把大模型算力与时间集中到真正含数值的论文上，**初筛必须拆成两个串联子步骤**（详见 [screening-and-ocr.md](references/screening-and-ocr.md)）：

### 子步一：全文检索初筛（面向真实观测，早停 Pass 掉非目标）
1. **0 Token 代码全文预筛（Stage 0-A）**：
   - 使用 [`scripts/prefilter_template.py`](scripts/prefilter_template.py) 流式读取全文（页数上限 60 页，读完即释内存）；
   - 同步扫描：**目标要素词 + 观测行为词 + 仪器量纲词 + 负向排除域 + 图表页码线索**；
   - 明显跨学科非目标且零目标词篇目直接由脚本落盘 `is_valid="no"`，**0 Token 拦截**；
   - **安全校验**：修改任何代码预筛跳过规则前，必须先在已审样本集上跑混淆矩阵回测（`--backtest`），确保真阳性漏检 **`FN == 0`**。
2. **轻量 AI 观测初筛（Pass 1）**：
   - 仅读标题/摘要/方法/数据可用性及 Stage 0 扫出的关键词页码片段（短轮次 `<= 6–8` 轮、`low`/`flash` 档，**严禁渲图**）；
   - 判别**“是否存在独立真实野外/原位实测观测”**：
     - 凡仅使用遥感反演/再分析产品（如纯 GRACE、GLDAS、ERA5、MODIS）、纯经验公式估算（如纯 Penman PET）、纯数值/机器学习模型模拟预测、或纯室内微宇宙/土柱/传感器台架/材料催化实验 → **直接判 `is_valid="no"` 早停 Pass 掉**；
     - 完全直接复用公开权威站网（USGS、FLUXNET、EEA、国家监测网等）且无独立新增观测 → 标 `is_valid="existing_station"` 早停；
     - 确实含独立实测才标 `is_valid="yes"` 并打上载体优先级 `P1`–`P4` 与 `target_extract_pages`。

### 子步二：非数字化扫描件本地单独跑 OCR（Stage 0-B）
- **防漏采红线**：Stage 0-A 发现文本层极少（如全文 `< 200` 字符或前 3 页 `< 500` 字符）的扫描件 PDF，**严禁因搜不到关键词判 `no` 丢弃，也严禁在初筛阶段直接把几十页大图喂给多模态大模型**。
- **标准作业**：
  1. 代码预筛统一标为 `keyword_screen_status="needs_ocr_check"` 放行入专批队列；
  2. 本地批跑离线 OCR（macOS 首选原生 Apple Vision [`scripts/vision_ocr.swift`](scripts/vision_ocr.swift) 编译二进制；跨平台备选 `rapidocr-onnxruntime`），逐页文本缓存至 `data/processed/ocr_cache/{doi_slug}.json` 并改标 `ocr_done`；
  3. 对缓存的 OCR 文本重新走一次**子步一的关键词检索与观测初筛**，命中再进 Stage 2，无观测再安全 Pass 掉。

---

## 四、数值论文靶向提取：单 PDF 子 Agent + 自研 Plotback（Stage 2）

对总表中筛出的有效数值论文（`is_valid == "yes"` 且 `triage_priority` 属于 `P1`/`P2`/`P3`），按 [`cacherun`](https://github.com/GISWLH/cacherun) 规则**每篇 PDF 分配 1 个子 Agent**（详见 [plotback-extraction-loop.md](references/plotback-extraction-loop.md)）：

1. **写入隔离与统一 Helper 入口**：
   - 子 Agent 只能通过 `scripts/*_paper_helper.py` 写入自己的 `papers/{doi_tok}.json` 与 `Result/staging/{Output,Sugar}/`；
   - **禁止**绕过 helper 手写裸 CSV，**禁止**直接修改总表或 `Result/Output/`。
2. **分载体提取规约**：
   - **`P1_open_si`（开放仓库直采）**：从 Zenodo / PANGAEA / Dryad / Figshare / GitHub / ESM 下载原始数据至 `data/raw/si/{doi_tok}/`，转标准长表并标 `data_type="si_raw_file"`。
   - **`P2_table_or_text`（表格与正文提取）**：用 `dump-pages` 导出目标页文本与表格；严格剔除 SD/SE、相关系数和模型预测值；时段累计量必须按时段长度换算为标准速率并在 `extraction_error` 写明换算式；双版重复出版核对后只提一次。
   - **`P3_1d_curve_figure`（1D 曲线图数字化 — 强制使用自研 Plotback）**：
     基于 [GISWLH/plotback](https://github.com/GISWLH/plotback)（`digitizer_core` v1.1+）执行 5 步闭环：
     1. **裁切与第 1 次视觉审图**：运行 `render-figure` 紧贴图幅裁切原图，**必须调用 `read_file` 亲眼查看原图**，核对变量名、y 轴单位与题注量级、线型与图例颜色；
     2. **预检分流（`preflight`）**：先跑 `preflight`；若判 `reject` 立即停手并改标 `checked_unextractable` / `pending_extraction`；
     3. **标定与遮罩追踪**：用 `suggest-anchors` 辅助取锚点并核对；精细配置图例排除区域；默认采用 **`colour_model="unmix"`** 抗扫描模糊，同类/黑白图配 `--competitor` / `--style` / `--split-by continuity --seed`；按 `--tres daily|monthly|annual` 对齐时间步；标定要求 **$R^2 \ge 0.995$**；**被图例或交叉线挡住的区段必须如实留空，严禁插值或脑补**；
     4. **生成标准 CSV 与 Sugar 证据包**：输出长表 CSV（保留 `digitizer_core/<ver>+<sha>` 溯源与 `stem=` 绑定）及 `_original.png` / `_recreated.png` / `_comparison.png`；
     5. **第 2 次视觉对比自检**：**必须调用 `read_file` 亲眼查看 `*_comparison.png`**，确认提取结果精确贴合原图曲线。若异常，立即 `cleanup-paper` 删除错误产出并换参数重试最多 1 次，仍失败则规范标为 `pending_extraction`。
   - **`P4_unextractable_figure`**：确认为 2D 空间等值线、散点云等无法高保真还原图件，写清图号与原因后立即退出。

---

## 五、Checkpoint QC 回写总表与 Stage 4 坐标治理

详见 [checkpoint-and-coords.md](references/checkpoint-and-coords.md) 与模板 [`scripts/qc_checkpoint_template.py`](scripts/qc_checkpoint_template.py)。

1. **串行 Checkpoint 严格顺序**（必须在无任何子 Agent 写入 `staging/` 时由父会话串行执行）：
   1. **先跑 `qc_*`（不带 `--audit-final`）**：对 `Result/staging/Output/*.csv` 与 Sugar 图做零信任 Schema、命名、物理值域、$R^2$ 与页文本反查校验；合格者搬移入正式 `Result/Output/` 与 `Result/Sugar/`，不合格者移入 `quarantine`；
   2. **再跑 `sync_*`**：将单篇 `papers/*.json` 与正式 `Output/` 原子回写至 `manual_full_review.csv`、`doi_list.csv` 与 `outputs/literature/PDF_*.md`（**绝不能先 sync 后 qc**，否则滞留在 staging 的 CSV 会被 sync 误判失踪而降级为 `failed`）；
   3. **最后跑 `qc_* --audit-final`**：只读终审（严禁搬移正式目录文件），断言 **`quarantined == 0`** 且全局守恒律成立：**`downloaded == studied + not_studied`**。
2. **Stage 4 全库坐标批量补查**：主体提取完成后，集中从总表筛选 `coord_status != "verified"` 的已提取站点，结合原文附图配准、台站名检索与地名转换统一补全并原子回写。
