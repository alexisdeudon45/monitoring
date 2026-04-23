#!/usr/bin/env bash
# Collects RAM/swap metrics from /proc/meminfo
set -euo pipefail

TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

read_mem() { grep "^$1:" /proc/meminfo | awk '{print $2}'; }

TOTAL_KB=$(read_mem MemTotal)
FREE_KB=$(read_mem MemFree)
AVAILABLE_KB=$(read_mem MemAvailable)
BUFFERS_KB=$(read_mem Buffers)
CACHED_KB=$(read_mem Cached)
SRECLAIM_KB=$(read_mem SReclaimable)
USED_KB=$((TOTAL_KB - AVAILABLE_KB))
USAGE_PCT=$(echo "scale=2; $USED_KB * 100 / $TOTAL_KB" | bc)

SWAP_TOTAL_KB=$(read_mem SwapTotal)
SWAP_FREE_KB=$(read_mem SwapFree)
SWAP_USED_KB=$((SWAP_TOTAL_KB - SWAP_FREE_KB))
SWAP_PCT="0"
if [ "$SWAP_TOTAL_KB" -gt 0 ]; then
    SWAP_PCT=$(echo "scale=2; $SWAP_USED_KB * 100 / $SWAP_TOTAL_KB" | bc)
fi

# Top 5 memory-consuming processes
TOP_PROCS=$(ps aux --no-headers --sort=-%mem | head -5 | awk '{printf "{\"pid\":%s,\"name\":\"%s\",\"mem_pct\":%.1f},", $2, $11, $4}' | sed 's/,$//' | sed 's/^/[/;s/$/]/')
[ -z "$TOP_PROCS" ] && TOP_PROCS="[]"

cat <<EOF
{
  "timestamp": "$TIMESTAMP",
  "domain": "ram",
  "total_kb": $TOTAL_KB,
  "used_kb": $USED_KB,
  "free_kb": $FREE_KB,
  "available_kb": $AVAILABLE_KB,
  "buffers_kb": $BUFFERS_KB,
  "cached_kb": $CACHED_KB,
  "reclaimable_kb": $SRECLAIM_KB,
  "usage_percent": $USAGE_PCT,
  "swap_total_kb": $SWAP_TOTAL_KB,
  "swap_used_kb": $SWAP_USED_KB,
  "swap_free_kb": $SWAP_FREE_KB,
  "swap_usage_percent": $SWAP_PCT,
  "top_consumers": $TOP_PROCS
}
EOF
