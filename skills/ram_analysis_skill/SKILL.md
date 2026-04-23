# Skill: ram-analysis-skill

## 1. Name
`ram-analysis-skill`

## 2. Description
Analyses memory metrics: physical RAM usage, buffer/cache efficiency, swap pressure, and top memory consumers. Detects memory leaks, swap storms, and OOM risk.

## 3. Purpose
Domain expert for memory health. Alerts on high swap usage (indicates RAM pressure), large reclaimable memory being wasted, and processes consuming abnormal amounts of RAM.

## 4. Inputs
```json
{
  "metrics": {
    "total_kb": 16777216,
    "used_kb": 14000000,
    "usage_percent": 83.5,
    "swap_total_kb": 4194304,
    "swap_used_kb": 2000000,
    "swap_usage_percent": 47.6,
    "cached_kb": 500000,
    "top_consumers": [{"pid": 1234, "name": "firefox", "mem_pct": 12.3}]
  },
  "anomalies": ["usage_percent=83.5 exceeds threshold 80"]
}
```

## 5. Outputs
```json
{
  "status": "ok",
  "skill": "ram-analysis-skill",
  "data": {
    "domain": "ram",
    "status": "warning",
    "health_score": 62.0,
    "insights": "RAM at 83%, swap usage moderate. Firefox consuming 12% RAM.",
    "recommendations": ["Consider adding RAM", "Investigate firefox memory usage"]
  }
}
```

## 6. Dependencies
- crewai, langchain-openai
- skills/_base_analysis.py

## 7. Tools Used
- CrewAI agent with GPT-4o-mini

## 8. Execution Steps
1. Validate inputs
2. Compute available headroom and OOM risk
3. Run CrewAI analysis
4. Return structured report

## 9. Error Handling Strategy
- Fallback to heuristic scoring if LLM unavailable

## 10. Example Usage
```python
from skills.ram_analysis_skill.skill import RamAnalysisSkill
result = RamAnalysisSkill().run({"metrics": {...}})
```
