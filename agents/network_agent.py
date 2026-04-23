from typing import Any
from agents.base_agent import agent_result
from skills.network_analysis_skill.skill import NetworkAnalysisSkill


def run_network_agent(metrics: dict[str, Any], anomalies: list[str]) -> dict[str, Any]:
    result = NetworkAnalysisSkill().run({"metrics": metrics, "anomalies": anomalies})
    return agent_result("network", result)
