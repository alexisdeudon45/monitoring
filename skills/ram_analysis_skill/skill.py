

from skills._base_analysis import BaseAnalysisSkill


class RamAnalysisSkill(BaseAnalysisSkill):
    name = "ram-analysis-skill"
    domain = "ram"
    agent_role = "Memory Systems Specialist"
    agent_goal = (
        "Analyse RAM and swap metrics to detect memory pressure, "
        "OOM risk, swap storms, and abnormal per-process consumption."
    )
    agent_backstory = (
        "Expert in Linux memory management. You understand the distinction "
        "between used/available/cached memory, interpret swap usage as a RAM "
        "pressure indicator, and flag processes causing memory fragmentation."
    )

    def _build_task(self, metrics, anomalies):
        total_gb = round(metrics.get("total_kb", 0) / 1024 / 1024, 1)
        used_gb = round(metrics.get("used_kb", 0) / 1024 / 1024, 1)
        swap_pct = metrics.get("swap_usage_percent", 0)
        usage = metrics.get("usage_percent", 0)
        top = metrics.get("top_consumers", [])[:3]

        return (
            f"Analyse this memory state:\n"
            f"- RAM: {used_gb}GB / {total_gb}GB ({usage}%)\n"
            f"- Swap usage: {swap_pct}%\n"
            f"- Cached: {round(metrics.get('cached_kb', 0)/1024, 0)} MB\n"
            f"- Top consumers: {top}\n"
            f"- Anomalies: {anomalies or 'None'}\n\n"
            "Return JSON: {\"status\": \"healthy|warning|critical\", \"health_score\": 0-100, "
            "\"insights\": \"...\", \"recommendations\": [\"...\"]}"
        )
