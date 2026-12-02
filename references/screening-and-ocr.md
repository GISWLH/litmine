# 初筛两子步：锁定“真实观测”早停 + 扫描件本地离线 OCR

## 为什么要拆成两子步

大规模科研文献库中通常有 **45%–55%** 的篇目属于纯遥感反演产品、经验公式估算、纯数值/机器学习模型模拟或室内微宇宙台架实验。把它们全部交给昂贵的多模态模型逐页阅图，不仅浪费预算，还会引发配额耗尽。

---

## 子步一：全文检索初筛（面向真实观测，早停 Pass 掉非目标）

### 1. Stage 0-A：0 Token 代码全文预筛
- 使用 PyMuPDF 流式读取前 N 页（默认 60 页），读完立即释放内存；
- 同步检索四组信号：
  1. **目标要素词**（如 `pan evaporation`、`Class A pan`、`E601`）；
  2. **观测与实测行为词**（`observed`、`measured`、`field monitoring`、`station`）；
  3. **跨学科负向排除域**（如薄膜蒸发 `thin-film evaporation`、钙钛矿、光催化、临床医学）；
  4. **潜在图表与表格页码**（记录 `table_pages`、`figure_pages` 供下游直接打靶）。
- **FN == 0 回测门禁**：每次修改代码 prefilter 的排除规则前，必须在已人工/Agent 审定样本集上运行 `--backtest`，要求真阳性被误杀数 **FN == 0**（或接近 0）。

### 2. Pass 1：轻量 AI 观测初筛
- 仅喂给子 Agent 标题、摘要、方法、数据可用性与 Stage 0-A 提取出的关键词页码片段；
- **硬限制**：`<= 6–8` 轮、`low`/`flash` 档模型、**严禁渲染 PNG 图片**；
- **三分类早停规则**：
  - 仅遥感/再分析（GRACE/GLDAS/ERA5/MODIS）、纯公式 PET、纯数值/ML 模拟、纯室内台架/材料实验 → `is_valid="no"`，写证据立即退出；
  - 完全直接复用公开权威站网（USGS/FLUXNET/EEA 等）且无独立新观测 → `is_valid="existing_station"`，立即退出；
  - 确实含独立实测数值 → `is_valid="yes"` + 打标 `P1`–`P4` + `target_extract_pages`。

---

## 子步二：非数字化扫描件本地单独跑 OCR（Stage 0-B）

- **防漏采红线**：很多 1960s–1990s 经典观测文献或地方期刊 PDF 为纯扫描图（全文 `< 200` 字符或前 3 页 `< 500` 字符）。**绝对禁止因为代码搜不到关键词而判 `no` 丢弃！也绝不在初筛阶段直接把几十页大图喂给大模型做人肉 OCR！**
- **离线 OCR 标准作业流**：
  1. Stage 0-A 自动将低文本扫描件标为 `keyword_screen_status="needs_ocr_check"`，不进 skip；
  2. 在本机离线批量执行 OCR：
     - **macOS 首选**：编译并运行仓库内 [`scripts/vision_ocr.swift`](../scripts/vision_ocr.swift)（调用系统原生 `Vision.VNRecognizeTextRequest`，0 Token 消耗、离线高准确率）：
       ```bash
       swiftc -O scripts/vision_ocr.swift -o scripts/vision_ocr
       ```
     - **Linux / Windows 备选**：`pip install rapidocr-onnxruntime pymupdf`；
  3. 将逐页 OCR 文本持久化至 `data/processed/ocr_cache/{doi_slug}.json` 并把状态改为 `ocr_done`；
  4. 带着缓存的 OCR 文本**重新执行一遍子步一**，有实测则进入 Stage 2，无观测则安全早停。
