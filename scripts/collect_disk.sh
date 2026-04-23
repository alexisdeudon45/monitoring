#!/usr/bin/env bash
# Collects disk usage, I/O stats, and inode information
set -euo pipefail

TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

# Filesystem usage (exclude tmpfs/devtmpfs/overlay)
FS_JSON=$(df -BK --output=source,fstype,size,used,avail,pcent,target 2>/dev/null \
  | tail -n +2 \
  | grep -v -E "^(tmpfs|devtmpfs|overlay|none|udev|run)" \
  | awk '{
      gsub(/K/, "", $3); gsub(/K/, "", $4); gsub(/K/, "", $5); gsub(/%/, "", $6);
      printf "{\"device\":\"%s\",\"fstype\":\"%s\",\"total_kb\":%s,\"used_kb\":%s,\"avail_kb\":%s,\"usage_percent\":%s,\"mount\":\"%s\"},\n", $1,$2,$3,$4,$5,$6,$7
    }' \
  | sed '$ s/,$//' | tr -d '\n' | sed 's/^/[/;s/$/]/')
[ -z "$FS_JSON" ] && FS_JSON="[]"

# Inode usage for critical mounts
INODE_JSON=$(df -i 2>/dev/null \
  | tail -n +2 \
  | grep -v -E "^(tmpfs|devtmpfs|overlay|none|udev|run)" \
  | awk '{gsub(/%/,"",$5); printf "{\"device\":\"%s\",\"inodes_used\":\"%s\",\"inodes_avail\":\"%s\",\"inode_pct\":\"%s\",\"mount\":\"%s\"},\n", $1,$3,$4,$5,$6}' \
  | sed '$ s/,$//' | tr -d '\n' | sed 's/^/[/;s/$/]/' || echo "[]")
[ -z "$INODE_JSON" ] && INODE_JSON="[]"

# Block device I/O stats from /proc/diskstats (sda, vda, nvme0n1)
IO_JSON=$(awk '{
    if ($3 ~ /^(sd[a-z]|vd[a-z]|nvme[0-9]n[0-9])$/) {
        printf "{\"device\":\"%s\",\"reads_completed\":%s,\"reads_merged\":%s,\"sectors_read\":%s,\"ms_reading\":%s,\"writes_completed\":%s,\"writes_merged\":%s,\"sectors_written\":%s,\"ms_writing\":%s,\"io_in_progress\":%s},\n", $3,$4,$5,$6,$7,$8,$9,$10,$11,$12
    }
}' /proc/diskstats 2>/dev/null | sed '$ s/,$//' | tr -d '\n' | sed 's/^/[/;s/$/]/')
[ -z "$IO_JSON" ] && IO_JSON="[]"

cat <<EOF
{
  "timestamp": "$TIMESTAMP",
  "domain": "disk",
  "filesystems": $FS_JSON,
  "inodes": $INODE_JSON,
  "io_stats": $IO_JSON
}
EOF
