import logging
from datetime import datetime, timezone
from typing import Any

from crewai import Agent, Task, Crew

from skills.llm_factory import get_llm

logger = logging.getLogger(__name__)


class SystemAnalyzerSkill:
    """Cross-domain correlation and unified system narrative."""

    name = "system-analyzer-skill"

    def __init__(self):
        self._llm = get_llm()  # openai ou anthropic selon LLM_PROVIDER

    def run(self, inputs: dict[str, Any]) -> dict[str, Any]:
        domain_results = inputs.get("domain_results", {})
        if not domain_results:
            return self._error("MISSING_INPUT", "'domain_results' is required")

        try:
            analysis = self._correlate(domain_results)
            return {
                "status": "ok",
                "skill": self.name,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "data": analysis,
            }
        except Exception as exc:
            logger.exception("System analysis failed")
            return self._fallback(domain_results)

    def _correlate(self, domain_results: dict[str, Any]) -> dict[str, Any]:
        critical = [d for d, v in domain_results.items() if v.get("status") == "critical"]
        warning = [d for d, v in domain_results.items() if v.get("status") == "warning"]
        healthy = [d for d, v in domain_results.items() if v.get("status") == "healthy"]

        domain_summary = "\n".join(
            f"- {domain}: status={v.get('status')}, score={v.get('health_score')}, "
            f"insights={v.get('insights', '')[:200]}"
            for domain, v in domain_results.items()
        )

        analyst = Agent(
            role="Systems Analyst",
            goal="Identify cross-domain correlations and root causes from multi-domain metrics.",
            backstory=(
                "Expert in correlating CPU, RAM, disk, network, and security signals. "
                "You find root causes that span multiple subsystems."
            ),
            llm=self._llm,
            verbose=False,
            allow_delegation=False,
        )

        synthesizer = Agent(
            role="Technical Writer and Incident Commander",
            goal="Produce a clear, prioritised, actionable system health summary.",
            backstory="You turn technical findings into clear operator guidance.",
            llm=self._llm,
            verbose=False,
            allow_delegation=False,
        )

        analysis_task = Task(
            description=(
                f"Identify cross-domain patterns in this system state:\n{domain_summary}\n\n"
                f"Critical domains: {critical}\nWarning domains: {warning}\n"
                "Find correlations (e.g. memory pressure → swap disk I/O, "
                "security attack → CPU spike). Identify the most likely root cause."
            ),
            expected_output="A paragraph describing cross-domain correlations and root cause.",
            agent=analyst,
        )

        synthesis_task = Task(
            description=(
                "Using the analyst's findings, produce a JSON report with: "
                "overall_status, critical_domains, warning_domains, healthy_domains, "
                "cross_domain_insights (string), priority_actions (list of strings, max 5)."
            ),
            expected_output='JSON: {"overall_status": "...", "critical_domains": [], "warning_domains": [], "healthy_domains": [], "cross_domain_insights": "...", "priority_actions": []}',
            agent=synthesizer,
        )

        crew = Crew(
            agents=[analyst, synthesizer],
            tasks=[analysis_task, synthesis_task],
            verbose=False,
        )
        raw = str(crew.kickoff())

        import json, re
        match = re.search(r"\{[\s\S]*\}", raw)
        if match:
            try:
                result = json.loads(match.group())
                result.setdefault("critical_domains", critical)
                result.setdefault("warning_domains", warning)
                result.setdefault("healthy_domains", healthy)
                return result
            except json.JSONDecodeError:
                pass

        return self._fallback(domain_results)["data"]

    def _fallback(self, domain_results: dict[str, Any]) -> dict[str, Any]:
        critical = [d for d, v in domain_results.items() if v.get("status") == "critical"]
        warning = [d for d, v in domain_results.items() if v.get("status") == "warning"]
        healthy = [d for d, v in domain_results.items() if v.get("status") == "healthy"]
        overall = "critical" if critical else "warning" if warning else "healthy"

        return {
            "status": "ok",
            "skill": self.name,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "data": {
                "overall_status": overall,
                "critical_domains": critical,
                "warning_domains": warning,
                "healthy_domains": healthy,
                "cross_domain_insights": (
                    f"Rule-based analysis: {len(critical)} critical, {len(warning)} warning domains."
                ),
                "priority_actions": [
                    f"Investigate {d} (critical)" for d in critical
                ] + [f"Monitor {d} (warning)" for d in warning],
                "source": "rule_based_fallback",
            },
        }

    def _error(self, code: str, message: str) -> dict[str, Any]:
        logger.error("[%s] %s: %s", self.name, code, message)
        return {
            "status": "error",
            "skill": self.name,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "error": {"code": code, "message": message},
        }
