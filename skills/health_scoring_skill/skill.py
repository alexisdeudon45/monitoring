import logging
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger(__name__)

DOMAIN_WEIGHTS: dict[str, float] = {
    "security": 0.25,
    "cpu": 0.20,
    "ram": 0.20,
    "network": 0.15,
    "disk": 0.10,
    "gpu": 0.10,
}

CRITICAL_PENALTY = 10.0

GRADE_THRESHOLDS = [
    (90, "A"),
    (80, "B"),
    (70, "C"),
    (60, "D"),
    (0, "F"),
]


def _grade(score: float) -> str:
    for threshold, grade in GRADE_THRESHOLDS:
        if score >= threshold:
            return grade
    return "F"


def _status(score: float) -> str:
    if score >= 70:
        return "healthy"
    if score >= 40:
        return "warning"
    return "critical"


class HealthScoringSkill:
    """Weighted composite health score from all domain results."""

    name = "health-scoring-skill"

    def run(self, inputs: dict[str, Any]) -> dict[str, Any]:
        domain_results = inputs.get("domain_results", {})
        if not domain_results:
            return self._error("MISSING_INPUT", "'domain_results' is required")

        try:
            data = self._compute(domain_results)
            return {
                "status": "ok",
                "skill": self.name,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "data": data,
            }
        except Exception as exc:
            logger.exception("Health scoring failed")
            return self._error("SCORING_FAILED", str(exc))

    def _compute(self, domain_results: dict[str, Any]) -> dict[str, Any]:
        available_weights = {
            d: w for d, w in DOMAIN_WEIGHTS.items() if d in domain_results
        }

        total_weight = sum(available_weights.values())
        if total_weight == 0:
            return {"overall_score": 0.0, "grade": "F", "status": "critical"}

        domain_scores: dict[str, Any] = {}
        weighted_sum = 0.0
        critical_count = 0

        for domain, weight in available_weights.items():
            result = domain_results[domain]
            score = float(result.get("health_score", 0))
            normalized_weight = weight / total_weight
            weighted = round(score * normalized_weight, 2)
            weighted_sum += weighted
            if result.get("status") == "critical":
                critical_count += 1

            domain_scores[domain] = {
                "score": round(score, 1),
                "status": result.get("status", "unknown"),
                "weight": round(normalized_weight, 3),
                "weighted": weighted,
            }

        penalty = critical_count * CRITICAL_PENALTY
        final_score = max(0.0, min(100.0, weighted_sum - penalty))

        missing = [d for d in DOMAIN_WEIGHTS if d not in domain_results]

        return {
            "overall_score": round(final_score, 1),
            "grade": _grade(final_score),
            "status": _status(final_score),
            "domain_scores": domain_scores,
            "penalty_applied": critical_count > 0,
            "penalty_points": round(penalty, 1),
            "penalty_reason": f"{critical_count} critical domain(s)" if critical_count else None,
            "missing_domains": missing,
            "domains_scored": list(available_weights.keys()),
        }

    def _error(self, code: str, message: str) -> dict[str, Any]:
        logger.error("[%s] %s: %s", self.name, code, message)
        return {
            "status": "error",
            "skill": self.name,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "error": {"code": code, "message": message},
        }
