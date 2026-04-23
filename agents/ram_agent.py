from typing import Any
from agents.base_agent import agent_result
from skills.ram_analysis_skill.skill import RamAnalysisSkill


def run_ram_agent(metrics: dict[str, Any], anomalies: list[str]) -> dict[str, Any]:
    result = RamAnalysisSkill().run({"metrics": metrics, "anomalies": anomalies})
    return agent_result("ram", result)
