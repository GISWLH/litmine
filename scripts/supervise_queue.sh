#!/bin/bash
# Generic resident batch supervisor implementing zero-penalty quota sleep & exponential backoff.
#
# Usage:
#   QUEUE_CMD="python3 scripts/run_batch.py --limit 120 --concurrency 6" \
#   REMAINING_CMD="python3 -c 'import json;print(json.load(open(\"status.json\"))[\"not_studied\"])'" \
#   ./scripts/supervise_queue.sh [max_batches]

set -u

LOG=${LOG:-logs/run_chain.log}
HIST=${HIST:-logs/batch_history.tsv}
STOP=${STOP:-logs/chain.stop}
LOCK=${LOCK:-logs/chain.lock}
QUOTA_UNTIL=${QUOTA_UNTIL:-logs/quota_until}
QUEUE_CMD=${QUEUE_CMD:-""}
REMAINING_CMD=${REMAINING_CMD:-""}
MAX_BATCHES=${1:-0}

if [ -z "$QUEUE_CMD" ] || [ -z "$REMAINING_CMD" ]; then
  echo "Usage: set QUEUE_CMD and REMAINING_CMD environment variables." >&2
  exit 2
fi

mkdir -p "$(dirname "$LOG")" "$(dirname "$HIST")" "$(dirname "$LOCK")"

if [ -f "$LOCK" ]; then
  old=$(cat "$LOCK" 2>/dev/null || true)
  if [ -n "$old" ] && kill -0 "$old" 2>/dev/null; then
    echo "[chain] already running as pid $old; exiting cleanly" >> "$LOG"
    exit 0
  fi
fi
echo $$ > "$LOCK"

log() { echo "[chain] $(date '+%F %T') $*" >> "$LOG"; }
finish() { rm -f "$LOCK"; log "exit"; }
trap finish EXIT

wait_quota_window() {
  [ -f "$QUOTA_UNTIL" ] || return 0
  until=$(awk 'NF && $1 ~ /^[0-9]+$/ {print $1; exit}' "$QUOTA_UNTIL")
  [ -n "$until" ] || return 0
  now=$(date +%s)
  if [ "$until" -gt "$now" ]; then
    sleep_s=$((until - now))
    log "quota window closed until epoch=$until (${sleep_s}s); sleeping"
    end=$((now + sleep_s))
    while [ "$(date +%s)" -lt "$end" ]; do
      if [ -f "$STOP" ]; then
        log "stop file detected during quota sleep -> exit"
        return 1
      fi
      chunk=300
      left=$((end - $(date +%s)))
      [ "$left" -lt "$chunk" ] && chunk=$left
      [ "$chunk" -gt 0 ] && sleep "$chunk"
    done
  fi
  return 0
}

write_quota_until() {
  reset_s=$1
  kind=${2:-quota}
  until=$(( $(date +%s) + reset_s + 120 ))
  printf '%s  %s  %s\n' "$until" "$kind" "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" > "$QUOTA_UNTIL"
}

log "start pid=$$ max_batches=$MAX_BATCHES"
[ -f "$HIST" ] || printf "batch\tstart_utc\trem_before\trem_after\telapsed\tsummary\n" > "$HIST"

i=0
stall=0
backoff=1800  # 30m -> 1h -> 2h -> 4h (14400s cap)

while :; do
  if [ -f "$STOP" ]; then
    log "stop file present -> exit"
    rm -f "$STOP"
    break
  fi
  if [ "$MAX_BATCHES" -gt 0 ] && [ "$i" -ge "$MAX_BATCHES" ]; then
    log "reached max_batches=$MAX_BATCHES -> exit"
    break
  fi

  wait_quota_window || break
  rem_before=$(eval "$REMAINING_CMD" 2>/dev/null || echo -1)
  if [ "$rem_before" -lt 0 ] 2>/dev/null; then
    log "remaining count unreadable; retry in 120s"
    sleep 120
    continue
  fi
  if [ "$rem_before" -le 0 ] 2>/dev/null; then
    log "queue empty (remaining=$rem_before) -> exit"
    break
  fi

  i=$((i + 1))
  t0=$(date +%s)
  blog="logs/batch_$(date '+%Y%m%d_%H%M%S').log"
  log "batch $i start remaining=$rem_before log=$blog"
  eval "$QUEUE_CMD" > "$blog" 2>&1
  rc=$?
  dt=$(( $(date +%s) - t0 ))

  if [ "$rc" -ne 0 ]; then
    tail -5 "$blog" >> "$LOG"
    log "batch $i FAILED rc=$rc -> exit"
    break
  fi

  rem_after=$(eval "$REMAINING_CMD" 2>/dev/null || echo -1)
  summary=$(grep -h "BATCH_SUMMARY" "$blog" | tail -1 | sed 's/^BATCH_SUMMARY: //')
  printf "%s\t%s\t%s\t%s\t%ss\t%s\n" "$i" "$(date -u '+%FT%T')" "$rem_before" "$rem_after" "$dt" "$summary" >> "$HIST"

  if printf '%s' "$summary" | grep -q '"quota_stop": true'; then
    reset_s=$(printf '%s' "$summary" | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d.get("quota_reset_s") or "")' 2>/dev/null)
    kind=$(printf '%s' "$summary" | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d.get("quota_kind") or "quota")' 2>/dev/null)
    if [ -n "$reset_s" ] && [ "$reset_s" -gt 0 ] 2>/dev/null; then
      write_quota_until "$reset_s" "$kind"
      log "quota exhausted ($kind) -> sleeping ${reset_s}s until vendor reset"
    else
      write_quota_until "$backoff" "$kind"
      log "quota exhausted -> exponential backoff ${backoff}s"
      if [ "$backoff" -lt 14400 ]; then backoff=$((backoff * 2)); fi
    fi
    # Quota pause NEVER counts as a zero-progress stall or batch failure
    stall=0
    i=$((i - 1))
    continue
  fi

  backoff=1800
  rm -f "$QUOTA_UNTIL"

  if [ "$rem_after" -ge "$rem_before" ] 2>/dev/null; then
    stall=$((stall + 1))
    log "no progress on batch (stall=$stall)"
    if [ "$stall" -ge 2 ]; then
      log "two consecutive batches without progress -> exit for inspection"
      break
    fi
  else
    stall=0
  fi
  sleep 20
done
