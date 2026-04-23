import logging
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, HTTPException, BackgroundTasks, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.database import init_db, close_db
from graph.orchestration import run_monitoring_pipeline
from skills.database_manager_skill.skill import DatabaseManagerSkill
from skills.scheduler_skill.skill import SchedulerSkill

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Multi-Agent Monitoring Platform",
    description="AI-powered system monitoring via CrewAI + LangGraph",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

db_skill = DatabaseManagerSkill()
scheduler_skill = SchedulerSkill()


@app.on_event("startup")
async def startup():
    await init_db()
    scheduler_skill.run({"action": "start"})
    logger.info("API started")


@app.on_event("shutdown")
async def shutdown():
    scheduler_skill.run({"action": "stop"})
    await close_db()


# ---------- Request / Response models ----------

class MonitorRequest(BaseModel):
    domains: list[str] = ["cpu", "ram", "disk", "gpu", "network", "security"]
    save_results: bool = True


class ScheduleRequest(BaseModel):
    name: str
    cron_expression: str
    domains: list[str] = ["cpu", "ram", "disk", "gpu", "network", "security"]


# ---------- Endpoints ----------

@app.post("/monitor", summary="Run a full monitoring cycle")
async def monitor(req: MonitorRequest, background_tasks: BackgroundTasks):
    try:
        result = await run_monitoring_pipeline(req.domains)
        if req.save_results:
            background_tasks.add_task(db_skill.run, {
                "action": "save_report",
                "report": result,
            })
        return result
    except Exception as e:
        logger.exception("Monitor pipeline failed")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/reports", summary="List system reports")
async def list_reports(
    limit: int = Query(default=20, le=100),
    offset: int = Query(default=0),
):
    return db_skill.run({"action": "list_reports", "limit": limit, "offset": offset})


@app.get("/reports/{report_id}", summary="Get a specific report")
async def get_report(report_id: int):
    result = db_skill.run({"action": "get_report", "report_id": report_id})
    if result["status"] == "error":
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@app.get("/metrics/{domain}", summary="Get latest metrics for a domain")
async def get_metrics(domain: str, limit: int = Query(default=10, le=50)):
    return db_skill.run({"action": "get_metrics", "domain": domain, "limit": limit})


@app.post("/schedule", summary="Create a scheduled monitoring task")
async def create_schedule(req: ScheduleRequest):
    return scheduler_skill.run({
        "action": "create",
        "name": req.name,
        "cron_expression": req.cron_expression,
        "domains": req.domains,
    })


@app.delete("/schedule/{task_id}", summary="Remove a scheduled task")
async def delete_schedule(task_id: str):
    return scheduler_skill.run({"action": "delete", "task_id": task_id})


@app.get("/schedule", summary="List scheduled tasks")
async def list_schedules():
    return scheduler_skill.run({"action": "list"})


@app.get("/health", summary="API health check")
async def health_check():
    return {"status": "ok", "timestamp": datetime.utcnow().isoformat()}
