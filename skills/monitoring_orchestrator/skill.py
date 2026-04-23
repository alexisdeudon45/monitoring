import asyncio
import logging
import time
from datetime import datetime, timezone
from typing import Any

from skills.script_executor.skill import ScriptExecutorSkill
from skills.data_parser.skill import DataParserSkill

logger = logging.getLogger(__name__)

DOMAIN_SCRIPT_MAP = {
    "cpu": "collect_cpu",
    "ram": "collect_ram",
    "disk": "collect_disk",
    "gpu": "collect_gpu",
    "network": "collect_network",
    "security": "collect_security",
}


class MonitoringOrchestratorSkill:
    """Top-level coordinator: collect → parse → analyse → report."""

    name = "monitoring-orchestrator"

    def __init__(self):
        self._executor = ScriptExecutorSkill()
        self._parser = DataParserSkill()

    def run(self, inputs: dict[str, Any]) -> dict[str, Any]:
        domains = inputs.get("domains", list(DOMAIN_SCRIPT_MAP.keys()))
        parallel = inputs.get("parallel", True)

        start = time.monotonic()
        try:
            if parallel:
                domain_results = asyncio.run(self._collect_all(domains))
            else:
                domain_results = {d: self._collect_domain(d) for d in domains}
        except Exception as exc:
            logger.exception("Orchestration failed")
            return self._error("ORCHESTRATION_FAILED", str(exc))

        successes = {k: v for k, v in domain_results.items() if v.get("status") == "ok"}
        failures = {k: v for k, v in domain_results.items() if v.get("status") != "ok"}

        if not successes:
            return self._error("ALL_DOMAINS_FAILED", "No domain returned data", domain_results)

        # Import here to avoid circular imports
        from skills.system_analyzer_skill.skill import SystemAnalyzerSkill
        from skills.health_scoring_skill.skill import HealthScoringSkill

        sys_result = SystemAnalyzerSkill().run({"domain_results": successes})
        health_result = HealthScoringSkill().run({"domain_results": successes})

        duration_ms = int((time.monotonic() - start) * 1000)
        logger.info(
            "Orchestration complete: %d ok, %d failed, %dms",
            len(successes), len(failures), duration_ms,
        )

        return {
            "status": "ok",
            "skill": self.name,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "data": {
                "domains_collected": list(successes.keys()),
                "domains_failed": list(failures.keys()),
                "domain_results": successes,
                "domain_errors": failures,
                "system_report": sys_result.get("data", {}),
                "health_score": health_result.get("data", {}),
                "duration_ms": duration_ms,
            },
        }

    async def _collect_all(self, domains: list[str]) -> dict[str, Any]:
        tasks = {d: asyncio.to_thread(self._collect_domain, d) for d in domains}
        results = await asyncio.gather(*tasks.values(), return_exceptions=True)
        return {
            domain: (res if not isinstance(res, Exception) else self._error("EXCEPTION", str(res)))
            for domain, res in zip(tasks.keys(), results)
        }

    def _collect_domain(self, domain: str) -> dict[str, Any]:
        script = DOMAIN_SCRIPT_MAP.get(domain)
        if not script:
            return self._error("UNKNOWN_DOMAIN", f"No script mapped for domain: {domain}")

        exec_result = self._executor.run({"script": script})
        if exec_result["status"] != "ok":
            return exec_result

        parse_result = self._parser.run({
            "raw": exec_result["data"]["stdout"],
            "domain": domain,
        })
        if parse_result["status"] != "ok":
            return parse_result

        return {
            "status": "ok",
            "domain": domain,
            "parsed": parse_result["data"]["parsed"],
            "anomalies": parse_result["data"]["anomalies"],
            "execution_ms": exec_result["data"]["duration_ms"],
        }

    def _error(self, code: str, message: str, extra: Any = None) -> dict[str, Any]:
        result: dict[str, Any] = {
            "status": "error",
            "skill": self.name,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "error": {"code": code, "message": message},
        }
        if extra:
            result["data"] = extra
        return result
