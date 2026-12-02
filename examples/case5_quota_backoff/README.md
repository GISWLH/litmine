# Case 5: Zero-Penalty Quota Detection & Unattended Queue Supervision

> **Pitfall prevented**: Checking only `"usage limit reached"` missed `"You've reached your 5-hour usage limit"` and `"You've reached your weekly usage limit"`, silently burning 240+ paper retry counters into false business failures.

---

## Step 1 — Detect Any Quota / Credit / Rolling Window Variant

[`scripts/quota_guard.py`](../../scripts/quota_guard.py) covers 5-hour windows, weekly windows, credit depletion, `payment required`, `resource_exhausted`, and `429` errors:

```python
from pathlib import Path
from scripts.quota_guard import is_quota_error, quota_kind, parse_quota_reset_s, write_quota_until

err = "Error: You've reached your weekly usage limit. Resets in 5d 21h (Tue 12:33 AM)"
assert is_quota_error(err) is True
kind = quota_kind(err)                  # -> "weekly"
reset_s = parse_quota_reset_s(err)      # -> 507600 seconds
write_quota_until(Path("logs/quota_until"), reset_s, kind, sample=err)
```

When hit:
1. **Never** increment paper `attempts`;
2. **Never** write `is_valid` or `extraction_status="failed"`;
3. **Immediately** emit `quota_stop` and sleep until reset.

---

## Step 2 — Run the Unattended Queue Supervisor

[`scripts/supervise_queue.sh`](../../scripts/supervise_queue.sh) provides single-instance PID locking, `logs/quota_until` reset-window sleeping (+120s buffer), `30m -> 1h -> 2h -> 4h` fallback exponential backoff, zero-progress stall protection (ignoring quota pauses), and graceful stop:

```bash
chmod +x scripts/supervise_queue.sh
QUEUE_CMD="python3 my_driver.py --limit 120 --concurrency 6" \
REMAINING_CMD="python3 my_remaining_count.py" \
  ./scripts/supervise_queue.sh

# Stop gracefully after the current batch (or during quota sleep):
touch logs/chain.stop
```
