"""Shared base class for all domain analysis skills."""
import logging
from datetime import datetime, timezone
from typing import Any

from crewai import Agent, Task, Crew

from skills.llm_factory import get_llm

logger = logging.getLogger(__name__)


class BaseAnalysisSkill:
    """Base for CPU/RAM/Disk/GPU/Network/Security analysis skills."""

    name: str = "base-analysis"
    domain: str = ""
    agent_role: str = ""
    agent_goal: str = ""
    agent_backstory: str = ""

    def __init__(self):
        self._llm = get_llm()  # openai ou anthropic selon LLM_PROVIDER

    def run(self, inputs: dict[str, Any]) -> dict[str, Any]:
        metrics = inputs.get("metrics") or inputs.get("parsed", {})
        anomalies = inputs.get("anomalies", [])

        if not metrics:
            return self._error("MISSING_INPUT", "'metrics' is required")

        try:
            analysis = self._analyse(metrics, anomalies)
            return {
                "status": "ok",
                "skill": self.name,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "data": analysis,
            }
        except Exception as exc:
            logger.exception("Analysis failed for %s", self.domain)
            return self._error("ANALYSIS_FAILED", str(exc))

    def _analyse(self, metrics: dict[str, Any], anomalies: list[str]) -> dict[str, Any]:
        agent = Agent(
            role=self.agent_role,
            goal=self.agent_goal,
            backstory=self.agent_backstory,
            llm=self._llm,
            verbose=False,
            allow_delegation=False,
        )

        task_description = self._build_task(metrics, anomalies)
        task = Task(
            description=task_description,
            expected_output=(
                "A JSON object with keys: status (healthy/warning/critical), "
                "health_score (0-100), insights (string), recommendations (list of strings)"
            ),
            agent=agent,
        )

        crew = Crew(agents=[agent], tasks=[task], verbose=False)
        raw_output = crew.kickoff()

        return self._parse_crew_output(str(raw_output), metrics, anomalies)

    def _build_task(self, metrics: dict[str, Any], anomalies: list[str]) -> str:
        return (
            f"Analyse the following {self.domain.upper()} metrics and return a structured assessment.\n\n"
            f"METRICS:\n{metrics}\n\n"
            f"ANOMALIES DETECTED:\n{anomalies if anomalies else 'None'}\n\n"
            f"Return JSON with: status, health_score (0-100), insights, recommendations."
        )

    def _parse_crew_output(
        self, raw: str, metrics: dict[str, Any], anomalies: list[str]
    ) -> dict[str, Any]:
        import json, re

        match = re.search(r"\{[\s\S]*\}", raw)
        if match:
            try:
                parsed = json.loads(match.group())
                parsed.setdefault("domain", self.domain)
                parsed.setdefault("anomalies", anomalies)
                parsed.setdefault("raw_metrics", metrics)
                return parsed
            except json.JSONDecodeError:
                pass

        # Fallback: heuristic scoring if LLM output cannot be parsed
        return self._heuristic_fallback(metrics, anomalies)

    def _heuristic_fallback(
        self, metrics: dict[str, Any], anomalies: list[str]
    ) -> dict[str, Any]:
        score = 100.0 - (len(anomalies) * 15.0)
        score = max(0.0, min(100.0, score))
        status = "healthy" if score >= 70 else "warning" if score >= 40 else "critical"
        return {
            "domain": self.domain,
            "status": status,
            "health_score": score,
            "insights": f"Heuristic analysis: {len(anomalies)} anomalies detected.",
            "recommendations": [f"Investigate: {a}" for a in anomalies],
            "anomalies": anomalies,
            "raw_metrics": metrics,
            "source": "heuristic_fallback",
        }

    def _error(self, code: str, message: str) -> dict[str, Any]:
        logger.error("[%s] %s: %s", self.name, code, message)
        return {
            "status": "error",
            "skill": self.name,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "error": {"code": code, "message": message},
        }
