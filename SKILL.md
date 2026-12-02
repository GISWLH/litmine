---
name: litmine
description: >
  Unified end-to-end scientific literature mining and token-saving dispatch skill: three-layer
  master ledger (Result/doi_list.csv & Result/review/manual_full_review.csv), strict empty
  coordinate governance, two-branch pre-screening (split text-layer vs image-only PDFs ->
  keyword screen text PDFs & Mac-native Apple Vision `vision_ocr` (.accurate, Neural Engine,
  zero download/network) on image PDFs -> re-screen & merge final triage queue -> per-PDF
  sub-agent processing), resident-parent shared-prefix sub-agent dispatch (~93.7% cache hit vs
  wasteful -p --no-session cold-start loops, carrier-tiered turn caps, and zero-penalty
  quota/5h/weekly backoff), Plotback (GISWLH/plotback) curve digitization with 2x visual checks,
  and serial qc -> sync -> audit-final checkpointing.
---

# LitMine：科学文献挖掘一条龙与省 Token 派发规范

本技能整合了**端到端文献数据挖掘流水线**与**千篇级单 PDF 子 Agent 省 Token 派发专规**。相关项目分工：
- **DOI → PDF 获取与代理隔离**：[`paperget`](https://github.com/GISWLH/paperget)
- **图表曲线数字化引擎（Plotback）**：[`GISWLH/plotback`](https://github.com/GISWLH/plotback)（CLI `digitizer` / `digitizer_core` v1.1+）
- **要素具体口径、单位与排除域**：对应子项目 `{subproject}/AGENTS.md`

详细参考与即插模板：
- **总表三层规范**：[ledger-schema.md](references/ledger-schema.md)
- **文字/纯图分轨初筛与 Mac 本地 `vision_ocr`**：[screening-and-ocr.md](references/screening-and-ocr.md)
- **派发实测成本复盘**：[cost-postmortem.md](references/cost-postmortem.md)
- **前缀缓存与分级限轮次**：[prefix-cache-rules.md](references/prefix-cache-rules.md)
- **账单池隔离与配额退避**：[quota-backoff-spec.md](references/quota-backoff-spec.md)
- **Plotback 数字化闭环**：[plotback-extraction-loop.md](references/plotback-extraction-loop.md)
- **Checkpoint 串行与坐标治理**：[checkpoint-and-coords.md](references/checkpoint-and-coords.md)
- **模板与上线检查表**：[orchestrator_prompt.md](templates/orchestrator_prompt.md) · [subagent_prompt.md](templates/subagent_prompt.md) · [driver_checklist.md](templates/driver_checklist.md)

---

## 一、端到端阶段地图

```text
Stage A   获取与校验 PDF（paperget 三段式批量漏斗）
  ↓
Stage 0   初筛两步分流：先拆分「有文字 PDF」与「纯图片扫描 PDF」
  ├─ 分支 A（有文字 PDF）  → Python 脚本遍历全部正文文本做关键词筛查初筛
  └─ 分支 B（纯图片扫描件）→ Mac 本地 `vision_ocr`（Apple Silicon 神经网络引擎离线识别）
                            → 再走同等关键词脚本初筛
  ↓
Merge     汇总分支 A 与分支 B 形成最终初筛队列（+ 轻量观测验证 Pass 1）
  ↓
Stage 2   常驻父会话派生 1 篇 1 子 Agent 单独处理（is_valid=yes 且 P1/P2/P3，写入隔离，图件走 Plotback）
  ↓
Stage 3   父会话串行 Checkpoint（先 qc_* 验收搬移 → 再 sync_* 原子回写总表 → 最后 --audit-final）
  ↓
Stage 4   全库坐标批量补查（集中治理 coord_status != verified，禁止单篇猜坐标或填 0）
```

---

## 二、统一总表三层规范（Single Source of Truth）

所有文献状态必须在**流转索引表** `Result/doi_list.csv`（严格递进依赖）与**唯一真相源总表** `Result/review/manual_full_review.csv` 建档（详见 [ledger-schema.md](references/ledger-schema.md)）：

| 层级 | 核心字段 | 含义与填写红线 |
| :--- | :--- | :--- |
| **1. 通用流转与位置层** | `doi`, `title`, `pdf_status`, `pdf_path`, `sha256` | `doi` 小写规范化去重为主键；记录是否已下载校验 PDF |
| | `keyword_screen_status`, `is_valid` | `passed`/`rejected`/`needs_ocr_check`/`ocr_done`；真实原位观测：`yes` / `no` / `existing_station` / `pending_review` |
| | `data_type`, `triage_priority` | `si_raw_file` / `table` / `text` / `figure` / `figure_and_table`；分流：`P1_open_si` / `P2_table_or_text` / `P3_1d_curve_figure` / `P4_unextractable_figure` |
| | `figure_or_table`, `target_extract_pages` | 原文具体表/图与页码（供 Stage 2 直奔目标页） |
| | `extraction_status`, `stage2_agent_status`, `output_csv`, `reviewer_notes` | `extracted`/`pending_extraction`/`failed`、Stage 2 防重入标记、产物 CSV 路径、审阅证据 |
| **2. 坐标系与经纬度层** | `latitude`, `longitude`, `coord_status`, `coord_issue`, `coord_source` | `coord_status` 取 `verified` / `missing` / `ambiguous` / `suspect` / `resolved_external`。<br>**红线：无可靠坐标时经纬度必须严格留空 `""`，绝对禁止填 `0`、`0.0` 或猜区域中心**，命名 `unknown_longitude_unknown_latitude_{doi}[_{station_id}].csv` |
| **3. 要素特异扩展层** | 按 `{subproject}/AGENTS.md` 扩展 | • **`evapo`**：`pan_type`（`Class_A`/`E601`/`D20`/`GGI3000`/`Tank_20m2`/`Symons`/`Colorado`/`Floating`/`Piche`）、`installation_type`、`wire_mesh_screen`<br>• **`do`**：`water_body_type`、`sample_depth_m`、`analytical_method`、`instrument_model`<br>• **`groundwater`**：`well_type`、`aquifer_type`、`well_depth_m`、`measurement_datum`<br>• **`flux`**：塔高、传感器型号、与中心化基线站网去重标记 |

---

## 三、初筛两步分流：文字/纯图分轨 → Mac 本地 `vision_ocr` → 汇总最终初筛

1. **Step 1 · 拆分「有文字 PDF」与「纯图片 PDF」（0 Token）**：
   - 使用 [`scripts/prefilter_template.py`](scripts/prefilter_template.py) 流式扫描全文（上限 60 页）；有文字篇目走分支 A，纯图片/低文本扫描件（全文 `< 200` 字符或前 3 页 `< 500` 字符）标 `needs_ocr_check` 走分支 B，**绝不直接判 `no` 丢弃或直接喂大模型看图**。
2. **分支 A · 有文字 PDF 脚本关键词初筛**：
   - 遍历所有有文字 PDF 文本，匹配目标要素词、观测行为词、负向排除域与图表页码线索；明显非目标直接落盘 `is_valid="no"`；修改跳过规则前必须跑 `--backtest` 确保 **`FN == 0`**。
3. **分支 B · 纯图片 PDF 先走 Mac 本地 `vision_ocr`，再走后续初筛**：
   - **Mac 原生程序**：源码为 [`scripts/vision_ocr.swift`](scripts/vision_ocr.swift)（编译为 Apple Silicon 可执行文件 `scripts/vision_ocr`，**必须在 Mac 上运行**）；
   - **零模型下载、零网络**：直接调用 macOS 内置 Vision 框架（`VNRecognizeTextRequest`，识别级别 `.accurate`），算力走本机 **Apple Silicon 神经网络引擎**；
   - **标准输出与复筛**：每行输出文本 `text`、置信度 `confidence` 与边界框 `x/y/w/h` JSON 到 stdout，落盘缓存并改标 `ocr_done` 后走同样关键词脚本初筛。
4. **汇总最终初筛 → Pass 1 轻核 → 每篇单独派子 Agent**：
   - 调用 `merge_screening_branches()` 合并分支 A 与分支 B 形成最终初筛表；对模糊篇目跑 `<= 6–8` 轮纯文本 Pass 1 剔除纯遥感（GRACE/GLDAS/ERA5/MODIS）、纯公式 PET、纯模型模拟、纯室内实验（`no`）与纯公开站网复用（`existing_station`），随后仅对合并终表放行篇目每篇单独派发 1 个子 Agent。

---

## 四、单 PDF 子 Agent 省 Token 派发与配额保护

实测对比（[cost-postmortem.md](references/cost-postmortem.md)）：`evapo-parent-run` 用 **1 个常驻父会话派生 344 个子会话**，累计 **3.10 亿 `cache_read`**、子会话缓存命中率 **~93.7%**、**~$0.007/篇**；而 `do-coldstart-run` 用每篇 `command-code -p --no-session` 冷启动 + `--max-turns 120` 日烧 **$50+ 并打爆周额度**。`--no-session` 只是不落盘而非省钱，千篇队列**禁止**每篇 `-p` 冷启动循环。

1. **会话共享前缀 + 写入隔离**：**常驻父会话 Orchestrator（绝不读 PDF/图片）** 每次并发派 4–8 个原生子 Agent；子 Agent 仅写 `papers/{doi_tok}.json` 与 `Result/staging/**`（严禁碰总表和 `Result/Output/`）。Headless CLI 上线前必须先跑 **5 篇**核验 `cache_read / (input + cache_read) >= 90%`。
2. **静态前缀置顶 + 变量置底 + 幂等短路**：工具表与规范一字不差置顶（禁止时间戳/UUID/序号），仅将 `DOI`/`PDF`/`JSON`/`scan_summary` 置底；任务开头写明 `status=="ok"` 即退出。
3. **按载体分级限轮次**（禁止全局 `--max-turns 120`）：**初筛 `<= 6–8`**（禁渲图）；**`P2 <= 15–25`**；**`P1 <= 25–30`**；**`P3 <= 40–60`**（撞上限难篇不无限重扫）。
4. **独立账单池 & 全覆盖配额退避**（[`scripts/quota_guard.py`](scripts/quota_guard.py) · [`scripts/supervise_queue.sh`](scripts/supervise_queue.sh)）：正则覆盖 `5-hour` / `weekly` / `reached your .* limit` / `insufficient credits` / `payment required` / `429`。命中后**绝不扣论文重试次数、绝不写假业务失败**，立即停派（`quota_stop`）：含 `Resets in <N>d <N>h <N>m` 写 `logs/quota_until`（+120s 缓冲）睡至重置，否则按 `30m → 1h → 2h → 4h` 退避（不计入零进展熔断）。

---

## 五、靶向提取闭环：Plotback 与串行 Checkpoint（Stage 2–4）

1. **Stage 2 分载体提取**（统一通过 `scripts/*_paper_helper.py`）：
   - `P1_open_si`：直采开放仓库原始文件转长表；
   - `P2_table_or_text`：`dump-pages` 直取目标页，剔除 SD/SE/模型值并写明速率换算式；
   - `P3_1d_curve_figure`（强制 [GISWLH/plotback](https://github.com/GISWLH/plotback)）：`render-figure` + **第 1 次 `read_file` 看原图** → `preflight` → `suggest-anchors`（**$R^2 \ge 0.995$**）+ 图例遮罩 + **`colour_model="unmix"`**（**遮挡区如实留空，严禁插值**）→ 生成长表 CSV（`stem=` 溯源）与 Sugar 三联图 → **第 2 次 `read_file` 看 `*_comparison.png`**（异常即清错调参重试最多 1 次）；
   - `P4_unextractable_figure`：2D 等值线/散点云写清原因立即退出。
2. **Stage 3 严格串行 Checkpoint**（[`scripts/qc_checkpoint_template.py`](scripts/qc_checkpoint_template.py)）：在无子 Agent 写 `staging/` 时严格按 **`qc_*`（验收搬移） → `sync_*`（原子回写总表，严禁先于 `qc` 执行） → `qc_* --audit-final`（只读终审：`quarantined == 0` 且 `downloaded == studied + not_studied`）** 顺序运行。
3. **Stage 4 坐标治理**：集中补全总表中 `coord_status != "verified"` 站点并同步回写。
