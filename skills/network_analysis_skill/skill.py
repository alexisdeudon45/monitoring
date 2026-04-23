

from skills._base_analysis import BaseAnalysisSkill


class NetworkAnalysisSkill(BaseAnalysisSkill):
    name = "network-analysis-skill"
    domain = "network"
    agent_role = "Network Performance and Security Analyst"
    agent_goal = (
        "Detect packet errors, abnormal connection states (CLOSE_WAIT accumulation, "
        "TIME_WAIT storms), and DNS latency issues."
    )
    agent_backstory = (
        "Expert in Linux networking. You understand TCP state machine pathologies, "
        "interpret /proc/net/dev error counters, flag DNS latency >500ms, "
        "and detect connection leaks from CLOSE_WAIT counts >100."
    )

    def _build_task(self, metrics, anomalies):
        ifaces = metrics.get("interfaces", [])
        total_rx_errors = sum(int(i.get("rx_errors", 0)) for i in ifaces)
        total_tx_errors = sum(int(i.get("tx_errors", 0)) for i in ifaces)
        conns = metrics.get("connections", {})
        dns_ms = metrics.get("dns_latency_ms", "N/A")

        return (
            f"Analyse network state:\n"
            f"- Interfaces: {len(ifaces)} active\n"
            f"- RX errors: {total_rx_errors}, TX errors: {total_tx_errors}\n"
            f"- Connections: established={conns.get('established')}, "
            f"time_wait={conns.get('time_wait')}, close_wait={conns.get('close_wait')}, "
            f"listening={conns.get('listening')}\n"
            f"- DNS latency: {dns_ms}ms\n"
            f"- Anomalies: {anomalies or 'None'}\n\n"
            "Return JSON: {\"status\": \"healthy|warning|critical\", \"health_score\": 0-100, "
            "\"insights\": \"...\", \"recommendations\": [\"...\"]}"
        )
