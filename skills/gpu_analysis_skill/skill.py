

from skills._base_analysis import BaseAnalysisSkill


class GpuAnalysisSkill(BaseAnalysisSkill):
    name = "gpu-analysis-skill"
    domain = "gpu"
    agent_role = "GPU Performance and Thermal Engineer"
    agent_goal = (
        "Analyse GPU metrics to detect thermal throttling, VRAM saturation, "
        "power limit breaches, and driver-level errors."
    )
    agent_backstory = (
        "Expert in NVIDIA/AMD GPU architecture. You understand CUDA thermal "
        "throttle thresholds (85°C), VRAM pressure effects on ML training, "
        "and power delivery constraints."
    )

    def run(self, inputs):
        metrics = inputs.get("metrics") or inputs.get("parsed", {})
        if not metrics:
            return self._error("MISSING_INPUT", "'metrics' is required")

        # No GPUs is a valid non-critical state
        if metrics.get("vendor") == "none" or metrics.get("gpu_count", 0) == 0:
            from datetime import datetime, timezone
            return {
                "status": "ok",
                "skill": self.name,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "data": {
                    "domain": self.domain,
                    "status": "healthy",
                    "health_score": 100.0,
                    "insights": "No GPUs detected on this system.",
                    "recommendations": [],
                    "anomalies": [],
                },
            }
        return super().run(inputs)

    def _build_task(self, metrics, anomalies):
        gpus = metrics.get("gpus", [])
        summary = []
        for g in gpus:
            vram_pct = 0
            if g.get("mem_total_mb", 0) > 0:
                vram_pct = round(g.get("mem_used_mb", 0) / g["mem_total_mb"] * 100, 1)
            summary.append(
                f"GPU {g.get('index')}: {g.get('name')}, util={g.get('gpu_util_pct')}%, "
                f"VRAM={vram_pct}%, temp={g.get('temp_c')}°C, "
                f"power={g.get('power_draw_w')}/{g.get('power_limit_w')}W"
            )

        return (
            f"Analyse {len(gpus)} GPU(s) ({metrics.get('vendor')}):\n"
            + "\n".join(f"- {s}" for s in summary)
            + f"\n- Anomalies: {anomalies or 'None'}\n\n"
            "Return JSON: {\"status\": \"healthy|warning|critical\", \"health_score\": 0-100, "
            "\"insights\": \"...\", \"recommendations\": [\"...\"]}"
        )
