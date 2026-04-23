from typing import Any
from agents.base_agent import agent_result
from skills.system_analyzer_skill.skill import SystemAnalyzerSkill


def run_system_agent(domain_results: dict[str, Any]) -> dict[str, Any]:
    result = SystemAnalyzerSkill().run({"domain_results": domain_results})
    return agent_result("system", result)
