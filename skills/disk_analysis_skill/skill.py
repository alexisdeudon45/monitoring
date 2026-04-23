

from skills._base_analysis import BaseAnalysisSkill


class DiskAnalysisSkill(BaseAnalysisSkill):
    name = "disk-analysis-skill"
    domain = "disk"
    agent_role = "Storage and I/O Performance Engineer"
    agent_goal = (
        "Identify near-full volumes, inode exhaustion risk, and block device I/O saturation."
    )
    agent_backstory = (
        "Expert in Linux storage. You understand ext4/xfs inode limits, "
        "disk I/O wait times, and how full disks cause application crashes. "
        "You flag volumes >85% usage and inode usage >80% as risks."
    )

    def _build_task(self, metrics, anomalies):
        filesystems = metrics.get("filesystems", [])
        critical_fs = [
            f for f in filesystems if float(f.get("usage_percent", 0)) > 70
        ]

        return (
            f"Analyse disk state:\n"
            f"- Filesystems (high usage): {critical_fs}\n"
            f"- All filesystems count: {len(filesystems)}\n"
            f"- Inodes: {metrics.get('inodes', [])}\n"
            f"- I/O stats: {metrics.get('io_stats', [])}\n"
            f"- Anomalies: {anomalies or 'None'}\n\n"
            "Return JSON: {\"status\": \"healthy|warning|critical\", \"health_score\": 0-100, "
            "\"insights\": \"...\", \"recommendations\": [\"...\"]}"
        )

    def _heuristic_fallback(self, metrics, anomalies):
        filesystems = metrics.get("filesystems", [])
        max_usage = max(
            (float(f.get("usage_percent", 0)) for f in filesystems), default=0
        )
        score = max(0.0, 100.0 - max((max_usage - 70) * 3, 0) - len(anomalies) * 10)
        status = "healthy" if score >= 70 else "warning" if score >= 40 else "critical"
        return {
            "domain": self.domain,
            "status": status,
            "health_score": round(score, 1),
            "insights": f"Max disk usage: {max_usage}%. Anomalies: {len(anomalies)}.",
            "recommendations": [f"Investigate: {a}" for a in anomalies],
            "anomalies": anomalies,
            "raw_metrics": metrics,
            "source": "heuristic_fallback",
        }
