# 账单池隔离、全覆盖额度正则与无惩罚指数退避规范

## 1. 独立账单池意识

**模型名相同 ≠ 额度共享**：
- OpenCode Go 订阅池；
- Command Code GOAT（含 5 小时滚动窗口与 7 天周窗口）；
- 直连厂商 API Key（如按量计费余额）；
以上账单池各自独立结算。切换命令行工具或 provider 前，先确认该路线的独立窗口余额。

---

## 2. 全覆盖额度 / 欠费 / 限流正则

任何调度脚本捕获子 Agent 或 CLI 的 `stdout` / `stderr` 时，必须使用下列经过实战事故补齐的全覆盖正则（忽略大小写）：

```regex
(insufficient\s+credits|out\s+of\s+credits|credit\s+balance|payment\s+required|
resource_exhausted|insufficient_quota|quota\s+(?:reached|exceeded)|exceeded\s+your\s+quota|
rate\s*limit|too\s+many\s+requests|\b429\b|
usage\s+limit|5-?hour\s+(?:usage\s+)?limit|weekly\s+(?:usage\s+)?limit|
reached\s+your\s+\S*\s*limit|billing)
```

---

## 3. 命中配额上限后的三项强制保护动作

1. **零重试扣减**：绝不增加 `pass1_attempts` / `pass2_attempts` 计数，确保恢复后论文仍保有完整额度。
2. **绝不写假业务失败**：绝不允许把配额/余额/429 错误写进 `manual_full_review.csv` 的 `is_valid` 或 `extraction_status="failed"`。
3. **精准窗口休眠与指数退避**：
   - 若错误信息包含 `Resets in <N>d <N>h <N>m`（例如 `Resets in 5d 21h` 或 `Resets in 2h 23m`），调用 `scripts/quota_guard.py` 解析秒数，**额外加 120s 时钟漂移缓冲**写入 `logs/quota_until` 并直接睡至重置时间（避免每 30 分钟无效醒来空转 6 个并发探针）；
   - 若无明确重置提示，外层守护脚本 `scripts/supervise_queue.sh` 执行 **`1800s (30m) → 3600s (1h) → 7200s (2h) → 14400s (4h)`** 指数退避；一旦某批有推进则自动复位为 `1800s`，且所有 `quota_stop` 批次**不计入“零进展熔断”计数**。
