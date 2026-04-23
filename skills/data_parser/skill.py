import json
import logging
from datetime import datetime, timezone
from typing import Any

from skills.data_parser.utils import check_anomalies, validate_required, normalise

logger = logging.getLogger(__name__)


class DataParserSkill:
    """Parses and validates raw script stdout into structured domain data."""

    name = "data-parser"

    SUPPORTED_DOMAINS = {"cpu", "ram", "disk", "gpu", "network", "security"}

    def run(self, inputs: dict[str, Any]) -> dict[str, Any]:
        raw = inputs.get("raw", "")
        expected_domain = inputs.get("domain", "")

        if not raw:
            return self._error("MISSING_INPUT", "Input 'raw' is required")
        if not expected_domain:
            return self._error("MISSING_INPUT", "Input 'domain' is required")
        if expected_domain not in self.SUPPORTED_DOMAINS:
            return self._error(
                "UNKNOWN_DOMAIN",
                f"Domain '{expected_domain}' not supported. Valid: {self.SUPPORTED_DOMAINS}",
            )

        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError as exc:
            return self._error("PARSE_ERROR", f"Invalid JSON: {exc}")

        actual_domain = parsed.get("domain", "")
        if actual_domain and actual_domain != expected_domain:
            return self._error(
                "DOMAIN_MISMATCH",
                f"Expected domain '{expected_domain}', got '{actual_domain}'",
            )

        missing_fields = validate_required(expected_domain, parsed)
        if missing_fields:
            return self._error(
                "VALIDATION_ERROR",
                f"Missing required fields: {missing_fields}",
            )

        parsed = normalise(parsed)
        anomalies = check_anomalies(expected_domain, parsed)

        if anomalies:
            logger.warning("[%s] Anomalies in %s: %s", self.name, expected_domain, anomalies)

        return {
            "status": "ok",
            "skill": self.name,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "data": {
                "domain": expected_domain,
                "parsed": parsed,
                "warnings": [],
                "anomalies": anomalies,
            },
        }

    def _error(self, code: str, message: str) -> dict[str, Any]:
        logger.error("[%s] %s: %s", self.name, code, message)
        return {
            "status": "error",
            "skill": self.name,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "error": {"code": code, "message": message},
        }
