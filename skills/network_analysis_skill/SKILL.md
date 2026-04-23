# Skill: network-analysis-skill

## 1. Name
`network-analysis-skill`

## 2. Description
Analyses network interface stats, connection counts, and DNS latency. Detects packet loss, excessive TIME_WAIT connections, DNS degradation, and interface errors.

## 3. Purpose
Ensures network health and detects connectivity issues before they impact services. Flags CLOSE_WAIT accumulation (resource leak indicator) and high DNS latency.

## 4. Inputs
```json
{
  "metrics": {
    "interfaces": [{"iface": "eth0", "rx_bytes": 500000000, "tx_bytes": 200000000, "rx_errors": 0, "tx_errors": 0}],
    "connections": {"established": 150, "time_wait": 45, "close_wait": 3, "listening": 12},
    "dns_latency_ms": 28
  },
  "anomalies": []
}
```

## 5. Outputs
```json
{
  "status": "ok",
  "skill": "network-analysis-skill",
  "data": {
    "domain": "network",
    "status": "healthy",
    "health_score": 92.0,
    "insights": "Network healthy. 150 established connections. DNS 28ms.",
    "recommendations": []
  }
}
```

## 6. Dependencies
- crewai, langchain-openai

## 7. Tools Used
- CrewAI agent with GPT-4o-mini

## 8. Execution Steps
1. Check interface error rates
2. Evaluate connection state distribution
3. Assess DNS latency
4. Run CrewAI analysis
5. Return report

## 9. Error Handling Strategy
- LLM failure → heuristic fallback based on error rates and connection counts

## 10. Example Usage
```python
from skills.network_analysis_skill.skill import NetworkAnalysisSkill
result = NetworkAnalysisSkill().run({"metrics": {...}})
```
