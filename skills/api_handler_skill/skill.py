import asyncio
import logging
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger(__name__)

ROUTE_MAP = {
    ("monitor", "POST"),
    ("reports", "GET"),
    ("report", "GET"),
    ("metrics", "GET"),
    ("schedule", "POST"),
    ("schedule", "DELETE"),
    ("schedule", "GET"),
}


class ApiHandlerSkill:
    """Decoupled HTTP request handler — callable without a running server."""

    name = "api-handler-skill"

    def run(self, inputs: dict[str, Any]) -> dict[str, Any]:
        route = inputs.get("route", "")
        method = inputs.get("method", "GET").upper()
        body = inputs.get("body", {})
        path_params = inputs.get("path_params", {})
        query_params = inputs.get("query_params", {})

        if not route:
            return self._response(422, self._error("MISSING_INPUT", "'route' is required"))

        if (route, method) not in ROUTE_MAP:
            return self._response(404, self._error("NOT_FOUND", f"Route {method} /{route} not found"))

        try:
            return self._dispatch(route, method, body, path_params, query_params)
        except Exception as exc:
            logger.exception("API handler error on %s %s", method, route)
            return self._response(500, self._error("INTERNAL_ERROR", str(exc)))

    def _dispatch(
        self,
        route: str,
        method: str,
        body: dict,
        path_params: dict,
        query_params: dict,
    ) -> dict[str, Any]:
        if route == "monitor" and method == "POST":
            from skills.monitoring_orchestrator.skill import MonitoringOrchestratorSkill
            domains = body.get("domains", ["cpu", "ram", "disk", "gpu", "network", "security"])
            result = MonitoringOrchestratorSkill().run({"domains": domains})
            status = 200 if result["status"] == "ok" else 500
            return self._response(status, result)

        if route == "reports" and method == "GET":
            from skills.database_manager_skill.skill import DatabaseManagerSkill
            result = DatabaseManagerSkill().run({
                "action": "list_reports",
                "limit": int(query_params.get("limit", 20)),
                "offset": int(query_params.get("offset", 0)),
            })
            return self._response(200, result)

        if route == "report" and method == "GET":
            report_id = path_params.get("report_id")
            if not report_id:
                return self._response(422, self._error("MISSING_PARAM", "'report_id' path param required"))
            from skills.database_manager_skill.skill import DatabaseManagerSkill
            result = DatabaseManagerSkill().run({"action": "get_report", "report_id": report_id})
            status = 200 if result["status"] == "ok" else 404
            return self._response(status, result)

        if route == "metrics" and method == "GET":
            domain = query_params.get("domain", "")
            if not domain:
                return self._response(422, self._error("MISSING_PARAM", "'domain' query param required"))
            from skills.database_manager_skill.skill import DatabaseManagerSkill
            result = DatabaseManagerSkill().run({
                "action": "get_metrics",
                "domain": domain,
                "limit": int(query_params.get("limit", 10)),
            })
            return self._response(200, result)

        if route == "schedule":
            from skills.scheduler_skill.skill import SchedulerSkill
            sched = SchedulerSkill()
            if method == "POST":
                result = sched.run({"action": "create", **body})
            elif method == "DELETE":
                task_id = path_params.get("task_id", "")
                result = sched.run({"action": "delete", "task_id": task_id})
            else:
                result = sched.run({"action": "list"})
            return self._response(200, result)

        return self._response(404, self._error("NOT_FOUND", f"Unhandled: {method} /{route}"))

    def _response(self, http_status: int, data: dict[str, Any]) -> dict[str, Any]:
        return {
            "status": "ok" if http_status < 400 else "error",
            "skill": self.name,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "http_status": http_status,
            "data": data,
        }

    def _error(self, code: str, message: str) -> dict[str, Any]:
        return {"error": {"code": code, "message": message}}
