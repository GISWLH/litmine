# 批处理驱动与守护脚本上线前 7 项自检清单

修改或上线任何 `run_*_workflow.py` 与 `supervise_*.sh` 前，必须逐项确认：

- [ ] **禁止冷启动队列循环**：没有在百篇/千篇队列上默认使用 `command-code -p --no-session` 或每篇无父前缀冷启动 `-p` 循环；
- [ ] **0-Token 预筛前置**：Stage 0 代码零命中篇目已由脚本直接写排除 JSON，不调用 LLM；
- [ ] **低文本扫描件离线 OCR**：扫描件先经本地 `vision_ocr` / `rapidocr` 提取缓存文本后再进入观测筛选；
- [ ] **子 Agent 严格写入隔离**：子 Agent 仅允许写 `papers/{doi_tok}.json` 与 `Result/staging/`；
- [ ] **按载体分级限轮次**：初筛 `<= 6–8`、`P2 <= 15–25`、`P1 <= 25–30`、`P3 <= 40–60`，不把撞上限难篇拖进每批无限重跑；
- [ ] **全覆盖配额守卫与退避**：配额正则覆盖 `5-hour` / `weekly` / `reached your .* limit` / `insufficient credits` / `429`，命中后不扣论文重试次数、不写假业务错并走窗口等待或指数退避；
- [ ] **串行 Checkpoint 顺序**：在无子 Agent 写入 `staging/` 时严格执行 **`qc_*` → `sync_*` → `qc_* --audit-final`**。
