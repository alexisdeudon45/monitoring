#!/usr/bin/env bash
# Collects security indicators: failed logins, open ports, SUID files, listening services
set -euo pipefail

TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

# Failed SSH logins in last 24h
FAILED_LOGINS=0
if [ -f /var/log/auth.log ]; then
    FAILED_LOGINS=$(grep -c "Failed password" /var/log/auth.log 2>/dev/null || echo "0")
elif [ -f /var/log/secure ]; then
    FAILED_LOGINS=$(grep -c "Failed password" /var/log/secure 2>/dev/null || echo "0")
fi

# Last 10 failed login attempts with IPs
FAILED_ATTEMPTS=$(grep "Failed password" /var/log/auth.log 2>/dev/null \
    | tail -10 \
    | awk '{for(i=1;i<=NF;i++) if($i=="from") printf "{\"ip\":\"%s\",\"user\":\"%s\"}", $(i+1), $(i-4); print ""}' \
    | grep -v "^$" | paste -sd ',' | sed 's/^/[/;s/$/]/' || echo "[]")
[ -z "$FAILED_ATTEMPTS" ] && FAILED_ATTEMPTS="[]"

# Open listening ports
OPEN_PORTS=$(ss -tlnp 2>/dev/null | tail -n +2 \
    | awk '{split($4,a,":"); printf "{\"port\":%s,\"address\":\"%s\"}", a[length(a)], a[1]}' \
    | grep -v "{\"port\":,}" | paste -sd ',' | sed 's/^/[/;s/$/]/' || echo "[]")
[ -z "$OPEN_PORTS" ] && OPEN_PORTS="[]"

# SUID files in /usr/bin /usr/sbin (limit 20 for safety)
SUID_FILES=$(find /usr/bin /usr/sbin -perm -4000 -maxdepth 1 2>/dev/null \
    | head -20 \
    | awk '{printf "\"%s\"", $0}' | paste -sd ',' | sed 's/^/[/;s/$/]/' || echo "[]")
[ -z "$SUID_FILES" ] && SUID_FILES="[]"

# Logged-in users
LOGGED_USERS=$(who 2>/dev/null | awk '{printf "{\"user\":\"%s\",\"tty\":\"%s\",\"from\":\"%s\"}", $1, $2, $5}' \
    | paste -sd ',' | sed 's/^/[/;s/$/]/' || echo "[]")
[ -z "$LOGGED_USERS" ] && LOGGED_USERS="[]"

# Check if firewall is active
FIREWALL_ACTIVE=false
if command -v ufw &>/dev/null && ufw status 2>/dev/null | grep -q "Status: active"; then
    FIREWALL_ACTIVE=true
elif command -v firewall-cmd &>/dev/null && firewall-cmd --state 2>/dev/null | grep -q "running"; then
    FIREWALL_ACTIVE=true
fi

# Packages with available security updates (debian/ubuntu)
SEC_UPDATES=0
if command -v apt-get &>/dev/null; then
    SEC_UPDATES=$(apt-get -s upgrade 2>/dev/null | grep -c "^Inst" || echo "0")
fi

cat <<EOF
{
  "timestamp": "$TIMESTAMP",
  "domain": "security",
  "failed_logins_total": $FAILED_LOGINS,
  "recent_failed_attempts": $FAILED_ATTEMPTS,
  "open_ports": $OPEN_PORTS,
  "suid_files": $SUID_FILES,
  "logged_in_users": $LOGGED_USERS,
  "firewall_active": $FIREWALL_ACTIVE,
  "pending_security_updates": $SEC_UPDATES
}
EOF
