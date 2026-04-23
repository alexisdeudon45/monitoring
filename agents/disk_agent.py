from typing import Any
from agents.base_agent import agent_result
from skills.disk_analysis_skill.skill import DiskAnalysisSkill


def run_disk_agent(metrics: dict[str, Any], anomalies: list[str]) -> dict[str, Any]:
    result = DiskAnalysisSkill().run({"metrics": metrics, "anomalies": anomalies})
    return agent_result("disk", result)
