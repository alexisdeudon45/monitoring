from typing import Any
from agents.base_agent import agent_result
from skills.cpu_analysis_skill.skill import CpuAnalysisSkill


def run_cpu_agent(metrics: dict[str, Any], anomalies: list[str]) -> dict[str, Any]:
    result = CpuAnalysisSkill().run({"metrics": metrics, "anomalies": anomalies})
    return agent_result("cpu", result)
