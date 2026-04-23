

from skills._base_analysis import BaseAnalysisSkill


class SecurityAnalysisSkill(BaseAnalysisSkill):
    name = "security-analysis-skill"
    domain = "security"
    agent_role = "Linux Security Analyst and Incident Responder"
    agent_goal = (
        "Identify active attacks, misconfigurations, and unpatched vulnerabilities. "
        "Prioritise findings by severity and provide actionable remediation steps."
    )
    agent_backstory = (
        "Expert in Linux hardening, intrusion detection, and CVE remediation. "
        "You flag failed logins >20 as brute-force, missing firewalls as critical, "
        "world-accessible database ports as high risk, and unpatched systems as medium risk."
    )

    def _build_task(self, metrics, anomalies):
        failed = metrics.get("failed_logins_total", 0)
        recent = metrics.get("recent_failed_attempts", [])[:3]
        ports = metrics.get("open_ports", [])
        firewall = metrics.get("firewall_active", False)
        updates = metrics.get("pending_security_updates", 0)
        users = metrics.get("logged_in_users", [])

        dangerous_ports = [
            p for p in ports
            if int(p.get("port", 0)) in (3306, 5432, 6379, 27017, 9200)
            and p.get("address", "") in ("0.0.0.0", "::")
        ]

        return (
            f"Security assessment:\n"
            f"- Failed logins: {failed} total, recent: {recent}\n"
            f"- Open ports: {len(ports)} total, dangerous exposed: {dangerous_ports}\n"
            f"- Firewall active: {firewall}\n"
            f"- Pending security updates: {updates}\n"
            f"- Logged-in users: {users}\n"
            f"- Anomalies: {anomalies or 'None'}\n\n"
            "Return JSON: {\"status\": \"healthy|warning|critical\", \"health_score\": 0-100, "
            "\"insights\": \"...\", \"recommendations\": [\"...\"]}"
        )

    def _heuristic_fallback(self, metrics, anomalies):
        score = 100.0
        failed = metrics.get("failed_logins_total", 0)
        if failed > 100:
            score -= 40
        elif failed > 20:
            score -= 20
        if not metrics.get("firewall_active", True):
            score -= 25
        score -= min(metrics.get("pending_security_updates", 0) * 0.5, 20)
        score -= len(anomalies) * 5
        score = max(0.0, min(100.0, score))
        status = "healthy" if score >= 70 else "warning" if score >= 40 else "critical"
        return {
            "domain": self.domain,
            "status": status,
            "health_score": round(score, 1),
            "insights": f"Security heuristic: {failed} failed logins, firewall={metrics.get('firewall_active')}.",
            "recommendations": [
                *(["Enable firewall"] if not metrics.get("firewall_active") else []),
                *(["Block brute-force IPs via fail2ban"] if failed > 20 else []),
                *[f"Investigate: {a}" for a in anomalies],
            ],
            "anomalies": anomalies,
            "raw_metrics": metrics,
            "source": "heuristic_fallback",
        }
