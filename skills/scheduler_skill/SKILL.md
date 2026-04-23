# Skill: scheduler-skill

## 1. Name
`scheduler-skill`

## 2. Description
Manages recurring monitoring tasks using APScheduler. Supports create, delete, list, start, and stop operations. Each scheduled task runs the monitoring orchestrator for configured domains.

## 3. Purpose
Enables fully automated, unattended monitoring. The scheduler runs independently of the HTTP API — metrics are collected on schedule and persisted to DB even without user requests.

## 4. Inputs
```json
{
  "action": "create",               // create | delete | list | start | stop
  "name": "Full system check",      // for create
  "cron_expression": "*/5 * * * *", // standard cron syntax, for create
  "task_id": "task-uuid",           // for delete
  "domains": ["cpu", "ram"]         // for create, defaults to all
}
```

## 5. Outputs
```json
{
  "status": "ok",
  "skill": "scheduler-skill",
  "data": {
    "action": "create",
    "task_id": "full-system-check-1714123456",
    "next_run": "2026-04-23T10:05:00Z"
  }
}
```

## 6. Dependencies
- apscheduler
- monitoring-orchestrator-skill
- database-manager-skill

## 7. Tools Used
- APScheduler BackgroundScheduler (CronTrigger)

## 8. Execution Steps
1. Validate action and required params
2. Parse cron expression
3. Create/delete/list APScheduler job
4. Persist task config to DB (for create)
5. Return task ID and next run time

## 9. Error Handling Strategy
- Invalid cron → INVALID_CRON with message
- Task not found (delete) → TASK_NOT_FOUND
- Scheduler not started → AUTO_START triggered

## 10. Example Usage
```python
from skills.scheduler_skill.skill import SchedulerSkill
sched = SchedulerSkill()
sched.run({"action": "start"})
sched.run({"action": "create", "name": "CPU check", "cron_expression": "*/5 * * * *", "domains": ["cpu"]})
```
