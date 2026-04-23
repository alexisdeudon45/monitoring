"""Tests for core skills: script-executor, data-parser, health-scoring."""
import json
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from skills.script_executor.skill import ScriptExecutorSkill
from skills.data_parser.skill import DataParserSkill
from skills.health_scoring_skill.skill import HealthScoringSkill


# ─── ScriptExecutorSkill ─────────────────────────────────────────────────────

def test_script_executor_missing_script_name():
    result = ScriptExecutorSkill().run({})
    assert result["status"] == "error"
    assert result["error"]["code"] == "MISSING_INPUT"


def test_script_executor_nonexistent_script(tmp_path):
    result = ScriptExecutorSkill().run({"script": "nonexistent", "scripts_dir": str(tmp_path)})
    assert result["status"] == "error"
    assert result["error"]["code"] == "SCRIPT_NOT_FOUND"


def test_script_executor_success(tmp_path):
    script = tmp_path / "test_metric.sh"
    script.write_text('#!/bin/bash\necho \'{"domain":"cpu","timestamp":"2026-01-01T00:00:00Z"}\'')
    script.chmod(0o755)

    result = ScriptExecutorSkill().run({"script": "test_metric", "scripts_dir": str(tmp_path)})
    assert result["status"] == "ok"
    assert result["data"]["exit_code"] == 0
    assert '"domain":"cpu"' in result["data"]["stdout"]


def test_script_executor_non_executable(tmp_path):
    script = tmp_path / "test_metric.sh"
    script.write_text("#!/bin/bash\necho hello")
    script.chmod(0o644)

    result = ScriptExecutorSkill().run({"script": "test_metric", "scripts_dir": str(tmp_path)})
    assert result["status"] == "error"
    assert result["error"]["code"] == "PERMISSION_DENIED"


# ─── DataParserSkill ─────────────────────────────────────────────────────────

CPU_RAW = json.dumps({
    "timestamp": "2026-04-23T10:00:00Z",
    "domain": "cpu",
    "cores": 8,
    "usage_percent": 45.0,
    "load_avg_1m": 1.5,
    "load_avg_5m": 1.2,
    "load_avg_15m": 1.0,
    "frequency_mhz": 2400,
    "temperature_celsius": 55.0,
    "context_switches": 100000,
    "interrupts": 50000,
    "model": "Intel Core i7",
})


def test_data_parser_valid_cpu():
    result = DataParserSkill().run({"raw": CPU_RAW, "domain": "cpu"})
    assert result["status"] == "ok"
    assert result["data"]["domain"] == "cpu"
    assert result["data"]["parsed"]["usage_percent"] == 45.0
    assert result["data"]["anomalies"] == []


def test_data_parser_missing_raw():
    result = DataParserSkill().run({"domain": "cpu"})
    assert result["status"] == "error"
    assert result["error"]["code"] == "MISSING_INPUT"


def test_data_parser_invalid_json():
    result = DataParserSkill().run({"raw": "not json", "domain": "cpu"})
    assert result["status"] == "error"
    assert result["error"]["code"] == "PARSE_ERROR"


def test_data_parser_anomaly_detection():
    hot_cpu = json.loads(CPU_RAW)
    hot_cpu["temperature_celsius"] = 95.0
    result = DataParserSkill().run({"raw": json.dumps(hot_cpu), "domain": "cpu"})
    assert result["status"] == "ok"
    assert any("temperature" in a for a in result["data"]["anomalies"])


# ─── HealthScoringSkill ──────────────────────────────────────────────────────

def test_health_scoring_all_healthy():
    domain_results = {
        "cpu": {"health_score": 90, "status": "healthy"},
        "ram": {"health_score": 85, "status": "healthy"},
        "disk": {"health_score": 95, "status": "healthy"},
    }
    result = HealthScoringSkill().run({"domain_results": domain_results})
    assert result["status"] == "ok"
    assert result["data"]["overall_score"] >= 70
    assert result["data"]["status"] == "healthy"
    assert result["data"]["grade"] in ("A", "B")


def test_health_scoring_critical_penalty():
    domain_results = {
        "security": {"health_score": 20, "status": "critical"},
        "cpu": {"health_score": 80, "status": "healthy"},
    }
    result = HealthScoringSkill().run({"domain_results": domain_results})
    assert result["status"] == "ok"
    assert result["data"]["penalty_applied"] is True
    assert result["data"]["penalty_points"] == 10.0


def test_health_scoring_empty_input():
    result = HealthScoringSkill().run({})
    assert result["status"] == "error"


def test_health_scoring_grade_mapping():
    result = HealthScoringSkill().run({"domain_results": {
        "cpu": {"health_score": 95, "status": "healthy"},
    }})
    assert result["data"]["grade"] == "A"
