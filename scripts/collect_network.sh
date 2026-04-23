#!/usr/bin/env bash
# Collects network interface stats, active connections, and DNS resolution time
set -euo pipefail

TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

# Interface stats from /proc/net/dev (skip lo)
IFACE_JSON=$(awk 'NR>2 && !/lo:/ {
    gsub(/:/, "", $1);
    printf "{\"iface\":\"%s\",\"rx_bytes\":%s,\"rx_packets\":%s,\"rx_errors\":%s,\"rx_drops\":%s,\"tx_bytes\":%s,\"tx_packets\":%s,\"tx_errors\":%s,\"tx_drops\":%s},\n", $1,$2,$3,$4,$5,$10,$11,$12,$13
}' /proc/net/dev 2>/dev/null | sed '$ s/,$//' | tr -d '\n' | sed 's/^/[/;s/$/]/')
[ -z "$IFACE_JSON" ] && IFACE_JSON="[]"

# Connection counts by state
CONN_ESTABLISHED=$(ss -tn state established 2>/dev/null | tail -n +2 | wc -l || echo "0")
CONN_TIME_WAIT=$(ss -tn state time-wait 2>/dev/null | tail -n +2 | wc -l || echo "0")
CONN_CLOSE_WAIT=$(ss -tn state close-wait 2>/dev/null | tail -n +2 | wc -l || echo "0")
CONN_LISTEN=$(ss -tln 2>/dev/null | tail -n +2 | wc -l || echo "0")

# DNS latency (resolve google.com, timeout 3s)
DNS_MS="null"
if command -v dig &>/dev/null; then
    DNS_RAW=$(dig +stats +time=3 google.com 2>&1 | grep "Query time:" | awk '{print $4}' || echo "")
    [ -n "$DNS_RAW" ] && DNS_MS="$DNS_RAW"
fi

# Default gateway
GATEWAY=$(ip route show default 2>/dev/null | awk '/default/ {print $3; exit}' || echo "unknown")

# IP addresses per interface
IP_JSON=$(ip -j addr show 2>/dev/null | python3 -c "
import sys, json
data = json.load(sys.stdin)
result = []
for iface in data:
    for addr in iface.get('addr_info', []):
        result.append({'iface': iface['ifname'], 'address': addr.get('local',''), 'family': addr.get('family','')})
print(json.dumps(result))
" 2>/dev/null || echo "[]")

cat <<EOF
{
  "timestamp": "$TIMESTAMP",
  "domain": "network",
  "interfaces": $IFACE_JSON,
  "connections": {
    "established": $CONN_ESTABLISHED,
    "time_wait": $CONN_TIME_WAIT,
    "close_wait": $CONN_CLOSE_WAIT,
    "listening": $CONN_LISTEN
  },
  "dns_latency_ms": $DNS_MS,
  "default_gateway": "$GATEWAY",
  "ip_addresses": $IP_JSON
}
EOF
