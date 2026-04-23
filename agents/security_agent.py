from typing import Any
from agents.base_agent import agent_result
from skills.security_analysis_skill.skill import SecurityAnalysisSkill


def run_security_agent(metrics: dict[str, Any], anomalies: list[str]) -> dict[str, Any]:
    result = SecurityAnalysisSkill().run({"metrics": metrics, "anomalies": anomalies})
    return agent_result("security", result)
