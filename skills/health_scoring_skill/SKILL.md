# Skill: health-scoring-skill

## 1. Name
`health-scoring-skill`

## 2. Description
Computes a weighted composite health score (0-100) from all domain results. Assigns domain weights based on criticality, applies penalty multipliers for critical status, and returns the final system health grade.

## 3. Purpose
Provides a single quantitative metric for system health. Used by dashboards, alerting, and trend analysis. The weighted model ensures security and CPU issues impact the score more than GPU.

## 4. Inputs
```json
{
  "domain_results": {
    "cpu": {"health_score": 68, "status": "warning"},
    "ram": {"health_score": 30, "status": "critical"},
    "disk": {"health_score": 90, "status": "healthy"},
    "gpu": {"health_score": 100, "status": "healthy"},
    "network": {"health_score": 85, "status": "healthy"},
    "security": {"health_score": 25, "status": "critical"}
  }
}
```

## 5. Outputs
```json
{
  "status": "ok",
  "skill": "health-scoring-skill",
  "data": {
    "overall_score": 52.3,
    "grade": "D",
    "status": "critical",
    "domain_scores": {
      "cpu": {"score": 68, "weight": 0.20, "weighted": 13.6},
      "security": {"score": 25, "weight": 0.25, "weighted": 6.25}
    },
    "penalty_applied": true,
    "penalty_reason": "2 critical domains",
    "trend": null
  }
}
```

## 6. Dependencies
- Python 3.10+
- No external LLM needed (deterministic calculation)

## 7. Tools Used
- Pure Python weighted scoring algorithm

## 8. Execution Steps
1. Apply domain weights (security 25%, cpu 20%, ram 20%, network 15%, disk 10%, gpu 10%)
2. Compute weighted sum of available domains
3. Apply critical domain penalty (-10 per critical domain)
4. Map score to grade (A-F) and status
5. Return full breakdown

## 9. Error Handling Strategy
- Missing domains → excluded from weighted average (weights redistributed)
- No data → score 0

## 10. Example Usage
```python
from skills.health_scoring_skill.skill import HealthScoringSkill
result = HealthScoringSkill().run({"domain_results": {...}})
```
