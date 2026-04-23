# Skill: system-analyzer-skill

## 1. Name
`system-analyzer-skill`

## 2. Description
Cross-domain synthesis skill. Receives all domain metric results, runs a multi-agent CrewAI crew to correlate findings (e.g. high CPU + high RAM + slow network → application overload), and produces a unified system narrative.

## 3. Purpose
Provides the "big picture" that individual domain agents cannot see. Correlates cross-domain patterns: a security brute-force attack causes CPU spikes; a memory leak eventually triggers disk swap writes; network degradation can be a symptom of CPU overload.

## 4. Inputs
```json
{
  "domain_results": {
    "cpu": {"status": "warning", "health_score": 68, "insights": "..."},
    "ram": {"status": "critical", "health_score": 30, "insights": "..."},
    "disk": {"status": "healthy", "health_score": 90, "insights": "..."}
  }
}
```

## 5. Outputs
```json
{
  "status": "ok",
  "skill": "system-analyzer-skill",
  "data": {
    "overall_status": "critical",
    "critical_domains": ["ram"],
    "warning_domains": ["cpu"],
    "healthy_domains": ["disk"],
    "cross_domain_insights": "High RAM usage causing swap activity which stresses disk I/O...",
    "priority_actions": ["Restart memory-leaking process", "Add RAM or kill background services"]
  }
}
```

## 6. Dependencies
- crewai, langchain-openai
- All domain analysis results

## 7. Tools Used
- CrewAI multi-agent crew (analyst + synthesizer)

## 8. Execution Steps
1. Categorise domains by status
2. Build cross-domain correlation task
3. Run 2-agent crew: analyst identifies patterns, synthesizer writes summary
4. Return unified system assessment

## 9. Error Handling Strategy
- Partial domain data → analyse available domains, note missing ones
- LLM failure → rule-based synthesis

## 10. Example Usage
```python
from skills.system_analyzer_skill.skill import SystemAnalyzerSkill
result = SystemAnalyzerSkill().run({"domain_results": {...}})
```
