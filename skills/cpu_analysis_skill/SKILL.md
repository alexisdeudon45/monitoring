# Skill: cpu-analysis-skill

## 1. Name
`cpu-analysis-skill`

## 2. Description
Analyses CPU metrics using a CrewAI agent. Evaluates usage, load averages, temperature, frequency, and context-switch rates to produce a health score and actionable recommendations.

## 3. Purpose
Domain expert for CPU behaviour. Detects overload, thermal throttling, frequency anomalies, and context-switch storms. Produces insights for system-analyzer aggregation.

## 4. Inputs
```json
{
  "metrics": {
    "usage_percent": 78.5,
    "load_avg_1m": 2.1,
    "load_avg_5m": 1.8,
    "load_avg_15m": 1.5,
    "cores": 8,
    "frequency_mhz": 2400,
    "temperature_celsius": 62.0,
    "context_switches": 120000,
    "interrupts": 80000
  },
  "anomalies": ["temperature_celsius=92 exceeds threshold 90"]
}
```

## 5. Outputs
```json
{
  "status": "ok",
  "skill": "cpu-analysis-skill",
  "timestamp": "2026-04-23T10:00:00Z",
  "data": {
    "domain": "cpu",
    "status": "warning",
    "health_score": 68.0,
    "insights": "CPU temperature near thermal limit. Load average healthy.",
    "recommendations": ["Check cooling system", "Monitor temperature trend"],
    "anomalies": [...],
    "raw_metrics": {...}
  }
}
```

## 6. Dependencies
- crewai, langchain-openai
- skills/_base_analysis.py

## 7. Tools Used
- CrewAI agent with GPT-4o-mini
- Heuristic fallback (no LLM required)

## 8. Execution Steps
1. Validate metrics input
2. Instantiate CrewAI agent with CPU expert role
3. Build analysis task with metrics + anomalies
4. Run crew, parse JSON output
5. Fallback to heuristic if LLM fails
6. Return structured analysis

## 9. Error Handling Strategy
- Missing metrics → MISSING_INPUT
- LLM timeout/failure → heuristic_fallback activated
- Invalid LLM JSON → regex extraction + fallback

## 10. Example Usage
```python
from skills.cpu_analysis_skill.skill import CpuAnalysisSkill
result = CpuAnalysisSkill().run({"metrics": {...}, "anomalies": []})
```
