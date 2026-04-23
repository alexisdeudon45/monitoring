#!/usr/bin/env bash
OUT="kernel_report.txt"

echo "=== Kernel Info ===" > "$OUT"
uname -a >> "$OUT"
echo >> "$OUT"

echo "--- Kernel cmdline ---" >> "$OUT"
cat /proc/cmdline >> "$OUT"
echo >> "$OUT"

echo "--- Kernel config ---" >> "$OUT"
if [ -f /proc/config.gz ]; then
    zcat /proc/config.gz >> "$OUT"
elif [ -f /boot/config-$(uname -r) ]; then
    cat /boot/config-$(uname -r) >> "$OUT"
else
    echo "No kernel config found" >> "$OUT"
fi
echo >> "$OUT"

echo "--- Loaded modules ---" >> "$OUT"
lsmod >> "$OUT"
