#!/usr/bin/env bash
OUT="system_report.txt"

echo "=== System Info ===" > "$OUT"

echo "--- OS Release ---" >> "$OUT"
cat /etc/os-release >> "$OUT"
echo >> "$OUT"

echo "--- Processes ---" >> "$OUT"
ps aux >> "$OUT"
echo >> "$OUT"

echo "--- Network ---" >> "$OUT"
ss -tulnp >> "$OUT"
ip addr >> "$OUT"
ip route >> "$OUT"
echo >> "$OUT"

echo "--- Filesystems ---" >> "$OUT"
df -h >> "$OUT"
mount >> "$OUT"
