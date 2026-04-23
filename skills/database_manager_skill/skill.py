import asyncio
import logging
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select, desc

from backend.database import get_session
from backend.models import SystemReport, MetricSnapshot, AnalysisResult

logger = logging.getLogger(__name__)


class DatabaseManagerSkill:
    """DB persistence layer: save and query monitoring data."""

    name = "database-manager-skill"

    ACTIONS = {
        "save_report", "list_reports", "get_report",
        "save_metrics", "get_metrics",
        "save_analysis", "get_analysis",
    }

    def run(self, inputs: dict[str, Any]) -> dict[str, Any]:
        action = inputs.get("action", "")
        if not action:
            return self._error("MISSING_INPUT", "'action' is required")
        if action not in self.ACTIONS:
            return self._error("ACTION_NOT_FOUND", f"Unknown action: {action}")

        try:
            return asyncio.run(self._dispatch(action, inputs))
        except Exception as exc:
            logger.exception("DB operation failed: %s", action)
            return self._error("DB_ERROR", str(exc))

    async def _dispatch(self, action: str, inputs: dict[str, Any]) -> dict[str, Any]:
        if action == "save_report":
            return await self._save_report(inputs)
        if action == "list_reports":
            return await self._list_reports(inputs)
        if action == "get_report":
            return await self._get_report(inputs)
        if action == "save_metrics":
            return await self._save_metrics(inputs)
        if action == "get_metrics":
            return await self._get_metrics(inputs)
        if action == "save_analysis":
            return await self._save_analysis(inputs)
        if action == "get_analysis":
            return await self._get_analysis(inputs)
        return self._error("ACTION_NOT_FOUND", action)

    async def _save_report(self, inputs: dict[str, Any]) -> dict[str, Any]:
        report = inputs.get("report", {})
        health = report.get("data", {}).get("health_score", {})
        system = report.get("data", {}).get("system_report", {})

        async with get_session() as session:
            row = SystemReport(
                overall_score=float(health.get("overall_score", 0)),
                overall_status=health.get("status", "unknown"),
                domain_scores=health.get("domain_scores", {}),
                summary=system.get("cross_domain_insights", ""),
                full_report=report,
            )
            session.add(row)
            await session.flush()
            report_id = row.id

        return self._ok("save_report", {"id": report_id, "message": "Report saved"})

    async def _list_reports(self, inputs: dict[str, Any]) -> dict[str, Any]:
        limit = int(inputs.get("limit", 20))
        offset = int(inputs.get("offset", 0))

        async with get_session() as session:
            stmt = (
                select(SystemReport)
                .order_by(desc(SystemReport.timestamp))
                .limit(limit)
                .offset(offset)
            )
            result = await session.execute(stmt)
            rows = result.scalars().all()

        data = [
            {
                "id": r.id,
                "timestamp": r.timestamp.isoformat(),
                "overall_score": r.overall_score,
                "overall_status": r.overall_status,
                "summary": r.summary[:200],
            }
            for r in rows
        ]
        return self._ok("list_reports", {"reports": data, "count": len(data)})

    async def _get_report(self, inputs: dict[str, Any]) -> dict[str, Any]:
        report_id = inputs.get("report_id")
        if not report_id:
            return self._error("MISSING_INPUT", "'report_id' is required")

        async with get_session() as session:
            row = await session.get(SystemReport, int(report_id))

        if not row:
            return self._error("NOT_FOUND", f"Report {report_id} not found")

        return self._ok("get_report", {
            "id": row.id,
            "timestamp": row.timestamp.isoformat(),
            "overall_score": row.overall_score,
            "overall_status": row.overall_status,
            "domain_scores": row.domain_scores,
            "summary": row.summary,
            "full_report": row.full_report,
        })

    async def _save_metrics(self, inputs: dict[str, Any]) -> dict[str, Any]:
        domain = inputs.get("domain", "")
        raw = inputs.get("raw_data", {})
        parsed = inputs.get("parsed_data")

        async with get_session() as session:
            row = MetricSnapshot(domain=domain, raw_data=raw, parsed_data=parsed)
            session.add(row)
            await session.flush()
            snap_id = row.id

        return self._ok("save_metrics", {"id": snap_id})

    async def _get_metrics(self, inputs: dict[str, Any]) -> dict[str, Any]:
        domain = inputs.get("domain", "")
        limit = int(inputs.get("limit", 10))

        async with get_session() as session:
            stmt = (
                select(MetricSnapshot)
                .where(MetricSnapshot.domain == domain)
                .order_by(desc(MetricSnapshot.timestamp))
                .limit(limit)
            )
            result = await session.execute(stmt)
            rows = result.scalars().all()

        data = [
            {
                "id": r.id,
                "timestamp": r.timestamp.isoformat(),
                "domain": r.domain,
                "parsed_data": r.parsed_data,
            }
            for r in rows
        ]
        return self._ok("get_metrics", {"domain": domain, "metrics": data})

    async def _save_analysis(self, inputs: dict[str, Any]) -> dict[str, Any]:
        a = inputs.get("analysis", {})
        async with get_session() as session:
            row = AnalysisResult(
                domain=a.get("domain", ""),
                health_score=float(a.get("health_score", 0)),
                status=a.get("status", "unknown"),
                insights=a.get("insights", ""),
                recommendations=a.get("recommendations"),
                raw_analysis=a,
            )
            session.add(row)
            await session.flush()
            return self._ok("save_analysis", {"id": row.id})

    async def _get_analysis(self, inputs: dict[str, Any]) -> dict[str, Any]:
        domain = inputs.get("domain", "")
        limit = int(inputs.get("limit", 10))

        async with get_session() as session:
            stmt = (
                select(AnalysisResult)
                .where(AnalysisResult.domain == domain)
                .order_by(desc(AnalysisResult.timestamp))
                .limit(limit)
            )
            result = await session.execute(stmt)
            rows = result.scalars().all()

        return self._ok("get_analysis", {
            "domain": domain,
            "results": [
                {
                    "id": r.id,
                    "timestamp": r.timestamp.isoformat(),
                    "health_score": r.health_score,
                    "status": r.status,
                    "insights": r.insights,
                }
                for r in rows
            ],
        })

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
