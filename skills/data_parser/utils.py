from dataclasses import dataclass, field
from typing import Any

# Anomaly thresholds per domain/metric
ANOMALY_THRESHOLDS: dict[str, dict[str, tuple[float, float]]] = {
    "cpu": {
        "usage_percent": (0.0, 95.0),
        "load_avg_1m": (0.0, 32.0),
        "temperature_celsius": (0.0, 90.0),
    },
    "ram": {
        "usage_percent": (0.0, 90.0),
        "swap_usage_percent": (0.0, 80.0),
    },
    "disk": {},  # checked per filesystem in skill
    "gpu": {
        "gpu_util_pct": (0.0, 100.0),
        "temp_c": (0.0, 90.0),
    },
    "network": {
        "dns_latency_ms": (0.0, 2000.0),
    },
    "security": {
        "failed_logins_total": (0.0, 50.0),
        "pending_security_updates": (0.0, 100.0),
    },
}

REQUIRED_FIELDS: dict[str, list[str]] = {
    "cpu": ["timestamp", "usage_percent", "load_avg_1m", "cores"],
    "ram": ["timestamp", "total_kb", "used_kb", "usage_percent"],
    "disk": ["timestamp", "filesystems"],
    "gpu": ["timestamp", "vendor", "gpus"],
    "network": ["timestamp", "interfaces", "connections"],
    "security": ["timestamp", "failed_logins_total", "open_ports"],
}


def check_anomalies(domain: str, data: dict[str, Any]) -> list[str]:
    anomalies = []
    thresholds = ANOMALY_THRESHOLDS.get(domain, {})
    for metric, (low, high) in thresholds.items():
        val = data.get(metric)
        if val is None or val == "null":
            continue
        try:
            v = float(val)
            if v < low:
                anomalies.append(f"{metric}={v} below minimum {low}")
            elif v > high:
                anomalies.append(f"{metric}={v} exceeds threshold {high}")
        except (TypeError, ValueError):
            pass

    # Special: disk usage per filesystem
    if domain == "disk":
        for fs in data.get("filesystems", []):
            pct = fs.get("usage_percent")
            if pct is not None:
                try:
                    if float(pct) > 85.0:
                        anomalies.append(
                            f"disk {fs.get('mount','?')} usage {pct}% exceeds 85%"
                        )
                except (TypeError, ValueError):
                    pass

    return anomalies


def validate_required(domain: str, data: dict[str, Any]) -> list[str]:
    missing = []
    for field_name in REQUIRED_FIELDS.get(domain, []):
        if field_name not in data or data[field_name] is None:
            missing.append(field_name)
    return missing


def normalise(data: dict[str, Any]) -> dict[str, Any]:
    for key in ("usage_percent", "swap_usage_percent", "gpu_util_pct", "mem_util_pct"):
        if key in data and data[key] is not None:
            try:
                data[key] = max(0.0, min(100.0, float(data[key])))
            except (TypeError, ValueError):
                pass
    return data
