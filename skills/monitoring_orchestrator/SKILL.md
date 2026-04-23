# Skill: monitoring-orchestrator

## 1. Name
`monitoring-orchestrator`

## 2. Description
Top-level coordination skill. Dispatches domain collection tasks (script-executor → data-parser → analysis agent) in parallel, aggregates results, and invokes system-analyzer + health-scoring to produce a unified system report.

## 3. Purpose
Implements the LangGraph orchestration layer. It is the single entry point called by the API and coordinates all other skills. It also manages execution concurrency via asyncio.

## 4. Inputs
```json
{
  "domains": ["cpu", "ram", "disk", "gpu", "network", "security"],
  "parallel": true
}
```

## 5. Outputs
```json
{
  "status": "ok",
  "skill": "monitoring-orchestrator",
  "timestamp": "2026-04-23T10:00:00Z",
  "data": {
    "domains_collected": ["cpu", "ram", "disk"],
    "domains_failed": ["gpu"],
    "domain_results": {
      "cpu": { ... },
      "ram": { ... }
    },
    "system_report": { ... },
    "health_score": { ... },
    "duration_ms": 3200
  }
}
```

## 6. Dependencies
- Python 3.10+
- asyncio
- script-executor skill
- data-parser skill
- All domain analysis skills
- system-analyzer-skill
- health-scoring-skill

## 7. Tools Used
- All collect_*.sh scripts (indirectly via script-executor)
- LangGraph graph state (graph/orchestration.py)

## 8. Execution Steps
1. Receive domain list
2. For each domain in parallel: run script-executor → data-parser → domain analysis skill
3. Collect successes and failures
4. Pass all domain results to system-analyzer-skill
5. Pass all analysis results to health-scoring-skill
6. Return unified report

## 9. Error Handling Strategy
- Per-domain failures are isolated: failed domains are reported but do not block others
- If all domains fail, return status: error
- System analyzer and health scorer fallback to partial data if some domains failed

## 10. Example Usage
```python
from skills.monitoring_orchestrator.skill import MonitoringOrchestratorSkill
skill = MonitoringOrchestratorSkill()
result = skill.run({"domains": ["cpu", "ram"]})
```
