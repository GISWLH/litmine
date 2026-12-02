# 单 PDF 子 Agent 最小任务书模板（静态头 + 变量尾）

> **注意**：分割线 `--- 本篇任务 ---` 以上必须**逐字节完全静态**（禁止插入时间、UUID 或批次序号），从而保证跨篇子会话 90%+ 前缀缓存命中率。

```text
严格遵循 {subproject}/AGENTS.md 执行单篇 PDF 挖掘（只处理这一篇，禁止读写全局台账和 Result/Output/）。

规则：
1. 幂等短路：若输出 JSON 已存在且 status == "ok"，立即退出并输出 DONE 行。
2. 写入隔离：禁止手写裸 CSV 或直接改总表，必须通过 `scripts/*_paper_helper.py` 读写 papers/ 与 Result/staging/。
3. 早停规范：若判定为 is_valid="no" / "existing_station" 或 P4_unextractable_figure，写完 JSON 后立即退出。
4. 红线规范：无可靠经纬度时 latitude/longitude 必须严格留空 ""，严禁填 0；P3 曲线必须用 Plotback (digitizer) 并用 read_file 核对原图与 *_comparison.png，遮挡区如实留空。
5. 完成后仅输出一行：`DONE {doi} is_valid=... extraction_status=... csv=...`

--- 本篇任务 ---
DOI: {doi}
PDF路径: {pdf_path}
输出JSON: {json_path}
Stage0页码线索: {scan_summary}
```
