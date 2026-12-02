# Case 4: Resident-Parent Shared Prefix Dispatch (~93.7% Cache Hit) vs Cold-Start Burn

> **Why session topology beats model swaps**: Running the same reasoning model across 1,000 papers costs **~$0.007/paper** from a resident parent session vs **$50+/day** in a per-paper `-p --no-session` cold-start loop.

---

## Measured Comparison (`evapo-parent-run` vs `do-coldstart-run`)

1. **Resident-Parent Orchestrator**:
   - **1 parent session** forked **344 per-PDF sub-agents** (`parent_id` shared), never opening any PDF or PNG in the parent itself.
   - Achieved **310M `cache_read`** vs **23.67M fresh input** (**~93.7% child cache hit rate**, buying shared rules/schemas at ~1/50 price → **~$0.007/paper**).
2. **Cold-Start `-p --no-session` Post-Mortem**:
   - `--no-session` is NOT a cost-saving flag — it only avoids writing session files to disk. Every cold-start `command-code -p` invocation re-buys tens of thousands of tokens of tool schemas and rules at full price (**0% cross-paper cache reuse**) while leaving 3,800+ orphan sessions.
   - Combined with blanket `--max-turns 120` and infinite backlog rescanning, cold-start loops burned **$50+/day** and blew weekly limits.

---

## Verify Before Scaling Any Headless Runner

Run a **5-paper pilot** and enforce `>= 90%` cache hit + zero prefix drift using [`scripts/quota_guard.py`](../../scripts/quota_guard.py):

```python
from scripts.quota_guard import check_prefix_stability, evaluate_cache_hit, turn_cap_for_carrier

passed, ratio = evaluate_cache_hit(tokens_input=23_670_000, tokens_cache_read=310_000_000)
assert passed and ratio >= 0.90

# Ensure static top / variable bottom across your prompt batch:
ok, msg = check_prefix_stability(batch_prompts, delimiter="--- 本篇任务 ---")
assert ok, msg

# Apply carrier-tiered turn caps instead of blanket --max-turns 120:
assert turn_cap_for_carrier("pass1_triage") == 8
assert turn_cap_for_carrier("P2_table_or_text") == 25
assert turn_cap_for_carrier("P3_1d_curve_figure") == 60
```

Ready-to-use templates live in [`templates/orchestrator_prompt.md`](../../templates/orchestrator_prompt.md), [`templates/subagent_prompt.md`](../../templates/subagent_prompt.md), and [`templates/driver_checklist.md`](../../templates/driver_checklist.md).
