# Stage 3 Checkpoint 串行闭环与 Stage 4 坐标治理

## Stage 3：严格串行 Checkpoint 顺序（生死红线）

每批子 Agent 全部返回、确认无任何进程正在向 `Result/staging/` 写入后，父会话**必须严格按 1 → 2 → 3 顺序串行执行**（详见示例模板 [`scripts/qc_checkpoint_template.py`](../scripts/qc_checkpoint_template.py)）：

1. **第 1 步：`scripts/qc_*_outputs.py`（不带 `--audit-final`）**
   - 对 `Result/staging/Output/*.csv` 与 `Result/staging/Sugar/*` 执行零信任验收：
     - 列名顺序与必填 Schema 完全匹配；
     - 文件名遵守 `{lon}_{lat}_{doi_tok}.csv` 或 `unknown_longitude_unknown_latitude_{doi_tok}.csv`；
     - 严禁出现 `0` / `0.0` 经纬度或单边坐标（有 lat 无 lon）；
     - 物理值域合法、非全空；
     - P3 数字化产物需绑齐 Sugar 三联图（`_original.png` / `_recreated.png` / `_comparison.png`）与 `$R^2 \ge 0.995$`；
     - 页文本数字反查（防止大模型幻觉造数）。
   - 合格文件原子搬移入正式 `Result/Output/` 与 `Result/Sugar/`；不合格文件移入 `Result/review/quarantine_agent/` 并记录确切失败原因。
2. **第 2 步：`scripts/sync_*_ledgers.py`**
   - 将单篇 `papers/*.json` 审查记录与已晋升正式目录的 `Result/Output/*.csv` 原子回写至 `manual_full_review.csv`、`doi_list.csv` 与 `outputs/literature/PDF_*.md`；
   - **为什么绝不能先 sync 后 qc？** 若先跑 sync，仍在 `staging/` 等待搬移的 CSV 会被 sync 在正式 `Output/` 中找不到，从而被误判为产出失踪并错误降级为 `extraction_status="failed"`！
3. **第 3 步：`scripts/qc_*_outputs.py --audit-final`**
   - 纯只读终审（严禁再搬移正式目录文件）；
   - 强制断言两个全局不变量：
     1. **`quarantined == 0`**（正式目录零脏文件）；
     2. **`downloaded == studied + not_studied`**（台账守恒律完全闭环）。

---

## Stage 4：全库坐标批量集中治理

单篇文献中若仅给出站点名称、地图附图而无精确经纬度表格，Stage 2 子 Agent 必须把 `latitude`/`longitude` **严格留空 `""`** 并标注 `coord_status`（`missing` / `ambiguous` / `suspect`），禁止在单篇中盲猜区域中心或填 `0`。

主体提取闭环后，统一进入 **Stage 4**：
- 从 `manual_full_review.csv` 集中筛出所有 `is_valid="yes"` 且 `coord_status != "verified"` 的已提取站点；
- 统一对照原文地图附图配准、权威台站名目录与地名检索补全精确坐标；
- 更新 `coord_status="resolved_external"` / `"verified"` 与 `coord_source`，并同步重命名对应 `Result/Output/*.csv` 与总表引用路径，最后再走一次 `--audit-final` 复验。
