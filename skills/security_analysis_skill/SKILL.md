# Skill: security-analysis-skill

## 1. Name
`security-analysis-skill`

## 2. Description
Analyses security indicators: failed login attempts, open ports, SUID file inventory, firewall status, logged-in users, and pending security updates. Detects active brute-force attempts and misconfigurations.

## 3. Purpose
Provides security posture scoring. Alerts on brute-force attacks in progress, missing firewall, excessive SUID binaries, and unpatched CVE exposure.

## 4. Inputs
```json
{
  "metrics": {
    "failed_logins_total": 142,
    "recent_failed_attempts": [{"ip": "192.168.1.100", "user": "root"}],
    "open_ports": [{"port": 22, "address": "0.0.0.0"}, {"port": 3306, "address": "0.0.0.0"}],
    "firewall_active": false,
    "pending_security_updates": 12
  },
  "anomalies": ["failed_logins_total=142 exceeds threshold 50"]
}
```

## 5. Outputs
```json
{
  "status": "ok",
  "skill": "security-analysis-skill",
  "data": {
    "domain": "security",
    "status": "critical",
    "health_score": 25.0,
    "insights": "Active brute-force on root (142 failures). No firewall. MySQL exposed on 0.0.0.0.",
    "recommendations": [
      "Enable UFW/firewalld immediately",
      "Block 192.168.1.100 via fail2ban",
      "Bind MySQL to 127.0.0.1",
      "Apply 12 pending security updates"
    ]
  }
}
```

## 6. Dependencies
- crewai, langchain-openai

## 7. Tools Used
- CrewAI agent with GPT-4o-mini

## 8. Execution Steps
1. Identify critical security signals (failed logins, no firewall)
2. Analyse port exposure risk
3. Run CrewAI security analysis
4. Return prioritised recommendations

## 9. Error Handling Strategy
- LLM failure → conservative heuristic scoring (fail-safe: lower score on unknowns)

## 10. Example Usage
```python
from skills.security_analysis_skill.skill import SecurityAnalysisSkill
result = SecurityAnalysisSkill().run({"metrics": {...}})
```
