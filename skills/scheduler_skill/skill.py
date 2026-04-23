import logging
import time
from datetime import datetime, timezone
from typing import Any

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

logger = logging.getLogger(__name__)

_scheduler: BackgroundScheduler | None = None


def _get_scheduler() -> BackgroundScheduler:
    global _scheduler
    if _scheduler is None:
        _scheduler = BackgroundScheduler(timezone="UTC")
    if not _scheduler.running:
        _scheduler.start()
    return _scheduler


def _run_monitoring_job(domains: list[str], task_id: str) -> None:
    logger.info("Scheduled job %s started", task_id)
    try:
        from skills.monitoring_orchestrator.skill import MonitoringOrchestratorSkill
        from skills.database_manager_skill.skill import DatabaseManagerSkill

        result = MonitoringOrchestratorSkill().run({"domains": domains})
        if result["status"] == "ok":
            DatabaseManagerSkill().run({"action": "save_report", "report": result})
        logger.info("Scheduled job %s completed", task_id)
    except Exception:
        logger.exception("Scheduled job %s failed", task_id)


class SchedulerSkill:
    """APScheduler-based task manager for recurring monitoring."""

    name = "scheduler-skill"

    ACTIONS = {"create", "delete", "list", "start", "stop"}

    def run(self, inputs: dict[str, Any]) -> dict[str, Any]:
        action = inputs.get("action", "")
        if not action or action not in self.ACTIONS:
            return self._error("INVALID_ACTION", f"Action must be one of {self.ACTIONS}")

        try:
            if action == "start":
                return self._start()
            if action == "stop":
                return self._stop()
            if action == "create":
                return self._create(inputs)
            if action == "delete":
                return self._delete(inputs)
            if action == "list":
                return self._list()
        except Exception as exc:
            logger.exception("Scheduler error on action: %s", action)
            return self._error("SCHEDULER_ERROR", str(exc))

    def _start(self) -> dict[str, Any]:
        sched = _get_scheduler()
        return self._ok("start", {"running": sched.running})

    def _stop(self) -> dict[str, Any]:
        global _scheduler
        if _scheduler and _scheduler.running:
            _scheduler.shutdown(wait=False)
        return self._ok("stop", {"running": False})

    def _create(self, inputs: dict[str, Any]) -> dict[str, Any]:
        name = inputs.get("name", "unnamed-task")
        cron_expr = inputs.get("cron_expression", "*/30 * * * *")
        domains = inputs.get("domains", ["cpu", "ram", "disk", "gpu", "network", "security"])

        try:
            trigger = CronTrigger.from_crontab(cron_expr, timezone="UTC")
        except Exception:
            return self._error("INVALID_CRON", f"Invalid cron expression: {cron_expr}")

        task_id = f"{name.lower().replace(' ', '-')}-{int(time.time())}"
        sched = _get_scheduler()

        job = sched.add_job(
            _run_monitoring_job,
            trigger=trigger,
            args=[domains, task_id],
            id=task_id,
            name=name,
            replace_existing=True,
        )

        next_run = job.next_run_time.isoformat() if job.next_run_time else None
        logger.info("Scheduled task created: %s, next run: %s", task_id, next_run)

        return self._ok("create", {
            "task_id": task_id,
            "name": name,
            "cron_expression": cron_expr,
            "domains": domains,
            "next_run": next_run,
        })

    def _delete(self, inputs: dict[str, Any]) -> dict[str, Any]:
        task_id = inputs.get("task_id", "")
        if not task_id:
            return self._error("MISSING_INPUT", "'task_id' is required")

        sched = _get_scheduler()
        job = sched.get_job(task_id)
        if not job:
            return self._error("TASK_NOT_FOUND", f"Task '{task_id}' not found")

        sched.remove_job(task_id)
        return self._ok("delete", {"task_id": task_id, "message": "Task removed"})

    def _list(self) -> dict[str, Any]:
        sched = _get_scheduler()
        jobs = sched.get_jobs()
        tasks = [
            {
                "task_id": j.id,
                "name": j.name,
                "next_run": j.next_run_time.isoformat() if j.next_run_time else None,
            }
            for j in jobs
        ]
        return self._ok("list", {"tasks": tasks, "count": len(tasks)})

    def _ok(self, action: str, data: dict[str, Any]) -> dict[str, Any]:
        return {
            "status": "ok",
            "skill": self.name,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "data": {"action": action, **data},
        }

    def _error(self, code: str, message: str) -> dict[str, Any]:
        logger.error("[%s] %s: %s", self.name, code, message)
        return {
            "status": "error",
            "skill": self.name,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "error": {"code": code, "message": message},
        }
