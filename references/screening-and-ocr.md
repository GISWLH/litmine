# 初筛两步分流：文字/纯图分轨 → Mac 本地 `vision_ocr` → 汇总最终初筛

在千篇级科学文献数据挖掘中，**初筛绝不能一刀切**：既要避免让大模型逐页通读 50% 的纯模型/遥感文，也要防止把缺少内嵌文本层的早期扫描老刊误杀。因此采用**“先拆有文字与纯图片 PDF → 两轨各自跑脚本关键词初筛 → 汇总最终初筛表 → 再每篇单独派 Agent”**的四步闭环。

---

## Step 1 · 先筛选出「有文字 PDF」与「纯图片 PDF」（0 Token）

使用单个 Python 脚本（参考 [`scripts/prefilter_template.py`](../scripts/prefilter_template.py) 的 `is_image_only_pdf_pages`）用 PyMuPDF 流式读取前 N 页（默认 60 页），读完即释放内存：
- **有文字分支（`text_pdf`）**：可提取字符充足，直接进入分支 A 遍历正文文本做关键词筛查；
- **纯图片分支（`needs_ocr_check`）**：全文可提取字符 `< 200` 或前 3 页 `< 500` 字符的扫描件，**绝不允许因搜不到关键词而判 `no` 丢弃，也绝不在初筛阶段直接喂给多模态大模型看大图**。

---

## Step 2 · 分支 A：有文字 PDF 脚本关键词初筛

写脚本遍历全部有文字 PDF 的提取文本，同步匹配四组信号：
1. **目标要素词**（如 `pan evaporation`、`Class A pan`、`E601`、`dissolved oxygen`、`Winkler`）；
2. **观测与实测行为词**（`observed`、`measured`、`in-situ`、`station`、`monitoring`）；
3. **跨学科负向排除域**（如薄膜蒸发 `thin-film evaporation`、钙钛矿、光催化、临床医学）；
4. **潜在图表与表格页码**（记录 `table_pages`、`figure_pages` 供下游靶向提取）。

> **FN == 0 回测门禁**：修改任何代码预筛跳过规则前，必须先在已审样本集上运行 `--backtest`（`backtest_confusion_matrix`），保证真阳性漏检 **`FN == 0`**。

---

## Step 3 · 分支 B：纯图片 PDF 先走 Mac 本地 `vision_ocr`，再走后续初筛

1. **Mac 原生离线 OCR 程序（`vision_ocr`）**：
   - 源码位于仓库 [`scripts/vision_ocr.swift`](../scripts/vision_ocr.swift)，编译为 Apple Silicon 原生可执行文件 `scripts/vision_ocr`（在项目生产环境中如 `do/scripts/vision_ocr`），**必须在 Mac 上运行**：
     ```bash
     swiftc -O scripts/vision_ocr.swift -o scripts/vision_ocr
     ```
   - **零模型下载、零网络请求**：直接调用 macOS 系统内置 **Vision 框架（`VNRecognizeTextRequest`）**，识别级别设为 **`.accurate`**；
   - **Apple 神经网络引擎加速**：算力完全运行在本机 **Apple Silicon Neural Engine**，无需外部 API Key 或云端推理；
   - **标准输出 JSON 格式**：结果直接打印到标准输出，每条包含识别文本 `text`、置信度 `confidence` 与归一化边界框 `x` / `y` / `w` / `h`：
     ```bash
     ./scripts/vision_ocr page_8.png > page_8_ocr.json
     ```
2. **缓存并走同等关键词初筛**：
   - 使用 `parse_vision_ocr_stdout()` 解析各页输出，持久化至 `data/processed/ocr_cache/{doi_slug}.json` 并改标 `ocr_done`；
   - 对汇总后的 OCR 文本运行**与分支 A 相同的关键词初筛脚本**，区分 `passed` 与 `rejected`。

---

## Step 4 · 汇总最终初筛 → 每篇独立子 Agent 单独处理

1. **汇总两分支结果**（参考 `merge_screening_branches()`）：将分支 A（有文字初筛结果）与分支 B（`vision_ocr` + 关键词初筛结果）按 `doi` 合并去重，写入 `manual_full_review.csv` 形成**最终初筛队列**；
2. **轻量观测复核（Pass 1）**：仅将最终放行篇目的标题/摘要/方法/命中页片段喂给轻量模型（`<= 6–8` 轮、**严禁渲图**），剔除纯遥感/再分析（GRACE/GLDAS/ERA5/MODIS）、纯公式 PET、纯模型模拟、纯室内实验（`is_valid="no"`）与纯公开站网复用（`is_valid="existing_station"`）；
3. **派发每篇单独 Agent**：经最终初筛确认有效的文献（`is_valid="yes"`），由常驻父会话按[前缀缓存派发规范](prefix-cache-rules.md)每篇派发 1 个独立子 Agent 做深度提取。
