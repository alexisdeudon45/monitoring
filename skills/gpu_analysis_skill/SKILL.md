# Skill: gpu-analysis-skill

## 1. Name
`gpu-analysis-skill`

## 2. Description
Analyses GPU metrics (utilisation, VRAM, temperature, power draw) for NVIDIA and AMD cards. Detects thermal throttling, VRAM saturation, and power limit breaches.

## 3. Purpose
Domain expert for GPU workloads. Essential for ML training environments, rendering nodes, and compute clusters. Detects hot GPUs and VRAM OOM conditions before they cause job failures.

## 4. Inputs
```json
{
  "metrics": {
    "vendor": "nvidia",
    "gpu_count": 2,
    "gpus": [
      {"index": 0, "name": "RTX 3090", "gpu_util_pct": 95, "mem_used_mb": 22000,
       "mem_total_mb": 24576, "temp_c": 82, "power_draw_w": 350, "power_limit_w": 350}
    ]
  },
  "anomalies": ["temp_c=82 near threshold 85"]
}
```

## 5. Outputs
```json
{
  "status": "ok",
  "skill": "gpu-analysis-skill",
  "data": {
    "domain": "gpu",
    "status": "warning",
    "health_score": 71.0,
    "insights": "GPU 0 near thermal limit. Power draw at maximum. VRAM 89% used.",
    "recommendations": ["Improve GPU cooling", "Reduce batch size to lower VRAM pressure"]
  }
}
```

## 6. Dependencies
- crewai, langchain-openai

## 7. Tools Used
- CrewAI agent with GPT-4o-mini

## 8. Execution Steps
1. Check if GPUs are present
2. Identify critical GPU metrics per card
3. Run CrewAI analysis
4. Return structured report

## 9. Error Handling Strategy
- No GPUs detected → healthy status with note
- LLM failure → heuristic fallback

## 10. Example Usage
```python
from skills.gpu_analysis_skill.skill import GpuAnalysisSkill
result = GpuAnalysisSkill().run({"metrics": {...}})
```
