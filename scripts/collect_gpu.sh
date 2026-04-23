#!/usr/bin/env bash
# Collects GPU metrics via nvidia-smi (NVIDIA) or rocm-smi (AMD)
set -euo pipefail

TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

collect_nvidia() {
    nvidia-smi --query-gpu=index,name,utilization.gpu,utilization.memory,memory.total,memory.used,memory.free,temperature.gpu,power.draw,power.limit,fan.speed,clocks.current.graphics,clocks.current.memory \
        --format=csv,noheader,nounits 2>/dev/null \
    | awk -F', ' '{
        printf "{\"index\":%s,\"name\":\"%s\",\"gpu_util_pct\":%s,\"mem_util_pct\":%s,\"mem_total_mb\":%s,\"mem_used_mb\":%s,\"mem_free_mb\":%s,\"temp_c\":%s,\"power_draw_w\":%s,\"power_limit_w\":%s,\"fan_pct\":%s,\"clock_gpu_mhz\":%s,\"clock_mem_mhz\":%s}", $1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13
    }' | paste -sd ',' | sed 's/^/[/;s/$/]/'
}

collect_amd() {
    # rocm-smi JSON output
    rocm-smi --showuse --showmemuse --showtemp --json 2>/dev/null || echo "[]"
}

GPUS="[]"
VENDOR="none"

if command -v nvidia-smi &>/dev/null && nvidia-smi &>/dev/null; then
    VENDOR="nvidia"
    GPUS=$(collect_nvidia)
    [ -z "$GPUS" ] && GPUS="[]"
elif command -v rocm-smi &>/dev/null; then
    VENDOR="amd"
    GPUS=$(collect_amd)
fi

GPU_COUNT=$(echo "$GPUS" | python3 -c "import sys,json; print(len(json.load(sys.stdin)))" 2>/dev/null || echo "0")

cat <<EOF
{
  "timestamp": "$TIMESTAMP",
  "domain": "gpu",
  "vendor": "$VENDOR",
  "gpu_count": $GPU_COUNT,
  "gpus": $GPUS
}
EOF
