# Skill: disk-analysis-skill

## 1. Name
`disk-analysis-skill`

## 2. Description
Analyses disk filesystems (usage, inodes) and block device I/O statistics. Detects near-full volumes, inode exhaustion, and I/O saturation.

## 3. Purpose
Prevents disk-full outages and flags I/O bottlenecks before they cause latency spikes. Checks each mount independently.

## 4. Inputs
```json
{
  "metrics": {
    "filesystems": [{"mount": "/", "usage_percent": 78, "avail_kb": 20000000}],
    "inodes": [{"mount": "/", "inode_pct": "45%"}],
    "io_stats": [{"device": "sda", "reads_completed": 10000, "writes_completed": 5000}]
  },
  "anomalies": ["disk / usage 87% exceeds 85%"]
}
```

## 5. Outputs
```json
{
  "status": "ok",
  "skill": "disk-analysis-skill",
  "data": {
    "domain": "disk",
    "status": "warning",
    "health_score": 65.0,
    "insights": "Root volume at 87%. Inode usage normal.",
    "recommendations": ["Clean /var/log", "Add disk space to / volume"]
  }
}
```

## 6. Dependencies
- crewai, langchain-openai

## 7. Tools Used
- CrewAI agent with GPT-4o-mini

## 8. Execution Steps
1. Extract critical filesystem mounts
2. Identify highest-usage volumes
3. Check inode utilisation
4. Analyse I/O stats for saturation
5. Return recommendations

## 9. Error Handling Strategy
- Falls back to heuristic if LLM unavailable

## 10. Example Usage
```python
from skills.disk_analysis_skill.skill import DiskAnalysisSkill
result = DiskAnalysisSkill().run({"metrics": {...}})
```
