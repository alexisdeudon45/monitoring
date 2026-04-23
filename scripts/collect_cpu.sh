#!/usr/bin/env bash
# Collects CPU metrics: usage, load, frequency, temperature, core count
set -euo pipefail

TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
CORES=$(nproc)
CPU_USAGE=$(top -bn1 | grep "Cpu(s)" | awk '{print $2}' | tr -d '%us,' || echo "0")
LOAD_1=$(cat /proc/loadavg | awk '{print $1}')
LOAD_5=$(cat /proc/loadavg | awk '{print $2}')
LOAD_15=$(cat /proc/loadavg | awk '{print $3}')
FREQ_MHZ=$(grep "cpu MHz" /proc/cpuinfo | head -1 | awk '{print $4}' || echo "0")
MODEL=$(grep "model name" /proc/cpuinfo | head -1 | cut -d: -f2 | xargs || echo "unknown")

# Temperature (if available via lm-sensors or thermal zone)
CPU_TEMP="null"
if command -v sensors &>/dev/null; then
    TEMP_RAW=$(sensors 2>/dev/null | grep -i "core 0" | awk '{print $3}' | tr -d '+°C' | head -1 || true)
    [ -n "$TEMP_RAW" ] && CPU_TEMP="$TEMP_RAW"
elif [ -f /sys/class/thermal/thermal_zone0/temp ]; then
    RAW=$(cat /sys/class/thermal/thermal_zone0/temp)
    CPU_TEMP=$(echo "scale=1; $RAW/1000" | bc)
fi

# Context switches and interrupts from /proc/stat
CTXT=$(grep "^ctxt" /proc/stat | awk '{print $2}' || echo "0")
INTR=$(grep "^intr" /proc/stat | awk '{print $2}' || echo "0")

cat <<EOF
{
  "timestamp": "$TIMESTAMP",
  "domain": "cpu",
  "cores": $CORES,
  "usage_percent": $CPU_USAGE,
  "load_avg_1m": $LOAD_1,
  "load_avg_5m": $LOAD_5,
  "load_avg_15m": $LOAD_15,
  "frequency_mhz": $FREQ_MHZ,
  "temperature_celsius": $CPU_TEMP,
  "context_switches": $CTXT,
  "interrupts": $INTR,
  "model": "$MODEL"
}
EOF
