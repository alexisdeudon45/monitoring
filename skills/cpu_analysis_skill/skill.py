

from skills._base_analysis import BaseAnalysisSkill


class CpuAnalysisSkill(BaseAnalysisSkill):
    name = "cpu-analysis-skill"
    domain = "cpu"
    agent_role = "Senior CPU Performance Engineer"
    agent_goal = (
        "Analyse CPU metrics to detect overload, thermal throttling, "
        "frequency scaling issues, and abnormal context switch rates."
    )
    agent_backstory = (
        "You have 15 years of Linux kernel and performance tuning experience. "
        "You interpret load averages relative to core count, flag temperatures "
        "above 85°C, and detect pathological context-switch rates (>500k/s per core)."
    )

    def _build_task(self, metrics, anomalies):
        cores = metrics.get("cores", 1)
        load = metrics.get("load_avg_1m", 0)
        load_ratio = round(load / max(cores, 1), 2)
        temp = metrics.get("temperature_celsius")
        usage = metrics.get("usage_percent", 0)

        return (
            f"Analyse this CPU state:\n"
            f"- Usage: {usage}%\n"
            f"- Load avg (1m): {load} (ratio to {cores} cores: {load_ratio})\n"
            f"- Temperature: {temp}°C\n"
            f"- Frequency: {metrics.get('frequency_mhz')} MHz\n"
            f"- Context switches: {metrics.get('context_switches')}\n"
            f"- Anomalies: {anomalies or 'None'}\n\n"
            "Return JSON: {\"status\": \"healthy|warning|critical\", \"health_score\": 0-100, "
            "\"insights\": \"...\", \"recommendations\": [\"...\"]}"
        )
