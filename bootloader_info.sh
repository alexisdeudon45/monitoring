#!/usr/bin/env bash
OUT="bootloader_report.txt"

echo "=== Bootloader / UEFI Info ===" > "$OUT"

if [ -d /sys/firmware/efi ]; then
    echo "EFI mode detected" >> "$OUT"
else
    echo "Legacy BIOS mode" >> "$OUT"
fi
echo >> "$OUT"

echo "--- EFI Boot Entries ---" >> "$OUT"
efibootmgr -v >> "$OUT"
echo >> "$OUT"

echo "--- systemd-boot ---" >> "$OUT"
bootctl status >> "$OUT"
echo >> "$OUT"

echo "--- GRUB config ---" >> "$OUT"
for f in /boot/grub/grub.cfg /boot/grub2/grub.cfg /etc/default/grub; do
    [ -f "$f" ] && cat "$f" >> "$OUT"
done
