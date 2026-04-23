#!/usr/bin/env bash
OUT="hardware_report.txt"

echo "=== Hardware Info ===" > "$OUT"

lscpu >> "$OUT"
echo >> "$OUT"

lsmem 2>/dev/null >> "$OUT"
echo >> "$OUT"

echo "--- PCI devices ---" >> "$OUT"
lspci -vvnnk >> "$OUT"
echo >> "$OUT"

echo "--- USB devices ---" >> "$OUT"
lsusb -v >> "$OUT"
echo >> "$OUT"

echo "--- Block devices ---" >> "$OUT"
lsblk -o NAME,SIZE,TYPE,MOUNTPOINT,MODEL >> "$OUT"
