# 数值论文靶向提取：分载体规约与 Plotback 闭环（Stage 2）

仅有 `is_valid == "yes"` 且属于 `P1`/`P2`/`P3` 的论文才会进入 Stage 2，由 [`cacherun`](https://github.com/GISWLH/cacherun) 派发 **1 篇 PDF = 1 个子 Agent**，且严格通过 `scripts/*_paper_helper.py` 写入 `papers/{doi_tok}.json` 与 `Result/staging/{Output,Sugar}/`。

---

## 四类数据载体处理规约

### `P1_open_si`（开放仓库直采）
- 从 Zenodo、PANGAEA、Dryad、Figshare、GitHub 或期刊 ESM 下载原始补充数据至 `data/raw/si/{doi_tok}/`；
- 校验站点字段、时间尺度与物理单位后转标准长表 CSV，标 `data_type="si_raw_file"`。

### `P2_table_or_text`（表格与正文数值提取）
- 使用 `dump-pages` 直接导出 `target_extract_pages` 文本与表格；
- 严格剔除 SD/SE、$R^2$、相关系数与模型拟合值；
- 时段累计量（如月总量 mm/month 转日均值 mm/d）必须按具体天数/时长换算为标准速率并在 `extraction_error` 列明确记录换算式；
- 双语/双版重复出版（如 *Angew. Chem.* `ange.` 与 `anie.` 同后缀同题）核对后仅提取一次并写去重备注。

### `P3_1d_curve_figure`（1D 曲线图数字化 — 绑定 GISWLH/plotback）
强制调用自研开源引擎 **[GISWLH/plotback](https://github.com/GISWLH/plotback)**（CLI `digitizer` / Python `digitizer_core` v1.1+）：

1. **紧贴裁切 + 第 1 次视觉审图（必看原图）**：
   运行 `render-figure` 裁切目标面板后，**必须调用 `read_file` 亲眼查看原图**，核对变量名、y 轴单位与图注真实量级（防止轴标写 `mm/month` 实为日均值）、图例颜色和线型。
2. **`preflight` 快速预检分流（约 1 秒）**：
   先运行 `preflight`（像素+OCR），若判为 `reject`（散点回归、等值线地图、流程框图等）立即停手，改标 `checked_unextractable` / `pending_extraction` 并写明原因。
3. **锚点标定 + 精细图例遮罩 + `unmix` 追踪**：
   - 使用 `suggest-anchors` 辅助获取坐标刻度锚点并核对旋转/剪切容差；
   - 精细配置图例排除区域（完整覆盖不透明图例色块与文字，避免误抓图例为数据点）；
   - 默认开启抗扫描退化 **`colour_model="unmix"`**（纸色 + $\alpha \times$ 墨色解混）；
   - 同色或黑白曲线配合 `--competitor` / `--style` / `--split-by continuity --seed`；
   - 固定时间网格使用 `--tres daily|monthly|annual`（曲线两端明确可见时加 `--x-endpoints`）；
   - 标定拟合度必须满足 **$R^2 \ge 0.995$**；
   - **不可见保留为空**：被图例框或交叉曲线遮挡的区段必须如实留空，**严禁插值或脑补**。
4. **输出 CSV 与 Sugar 对比证据包**：
   生成带 `digitizer_core/<ver>+<sha>` 溯源和 `stem=` 绑定的标准长表 CSV，以及 `_original.png` / `_recreated.png` / `_comparison.png`。
5. **第 2 次视觉对比审图（必看对比图）**：
   **必须调用 `read_file` 亲眼查看 `*_comparison.png`**，确认重绘结果精确贴合原图实测曲线。若发生错轴、串线、误把网格当数据或 `trace_sanity_failed`，**绝不放宽校验阈值**，立即 `cleanup-paper` 删除错误产出并调参重试最多 **1 次**，仍未通过则规范标为 `pending_extraction`。

### `P4_unextractable_figure`
确认为 2D 空间等值线、纯定性散点云或无定量标尺图件时，写清图号与不可提取原因，标 `checked_unextractable` / `pending_extraction` 立即退出。
