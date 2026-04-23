from typing import Any
from agents.base_agent import agent_result
from skills.gpu_analysis_skill.skill import GpuAnalysisSkill


def run_gpu_agent(metrics: dict[str, Any], anomalies: list[str]) -> dict[str, Any]:
    result = GpuAnalysisSkill().run({"metrics": metrics, "anomalies": anomalies})
    return agent_result("gpu", result)
