import logging
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from config import settings

logger = logging.getLogger(__name__)

SCRIPT_NOT_FOUND = "SCRIPT_NOT_FOUND"
PERMISSION_DENIED = "PERMISSION_DENIED"
TIMEOUT = "TIMEOUT"
EXEC_FAILED = "EXEC_FAILED"


class ScriptExecutorSkill:
    """Executes a bash collection script and returns raw stdout."""

    name = "script-executor"

    def run(self, inputs: dict[str, Any]) -> dict[str, Any]:
        script_name = inputs.get("script", "")
        scripts_dir = Path(inputs.get("scripts_dir", settings.scripts_dir))
        timeout = int(inputs.get("timeout_seconds", 15))
        env_override = inputs.get("env", {})

        if not script_name:
            return self._error("MISSING_INPUT", "Input 'script' is required")

        script_path = scripts_dir / f"{script_name}.sh"

        if not script_path.exists():
            return self._error(SCRIPT_NOT_FOUND, f"Script not found: {script_path}")

        if not script_path.stat().st_mode & 0o111:
            return self._error(PERMISSION_DENIED, f"Script not executable: {script_path}")

        start = time.monotonic()
        try:
            import os
            run_env = {**os.environ, **env_override}
            proc = subprocess.run(
                [str(script_path)],
                capture_output=True,
                text=True,
                timeout=timeout,
                env=run_env,
            )
            duration_ms = int((time.monotonic() - start) * 1000)

            if proc.returncode != 0:
                return self._error(
                    EXEC_FAILED,
                    f"Script exited with code {proc.returncode}",
                    extra={
                        "script": script_name,
                        "stdout": proc.stdout,
                        "stderr": proc.stderr,
                        "exit_code": proc.returncode,
                        "duration_ms": duration_ms,
                    },
                )

            logger.debug("Script %s completed in %dms", script_name, duration_ms)
            return {
                "status": "ok",
                "skill": self.name,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "data": {
                    "script": script_name,
                    "stdout": proc.stdout.strip(),
                    "stderr": proc.stderr.strip(),
                    "exit_code": proc.returncode,
                    "duration_ms": duration_ms,
                },
            }

        except subprocess.TimeoutExpired:
            return self._error(TIMEOUT, f"Script '{script_name}' timed out after {timeout}s")
        except PermissionError:
            return self._error(PERMISSION_DENIED, f"Permission denied running: {script_path}")
        except Exception as exc:
            logger.exception("Unexpected error running script %s", script_name)
            return self._error("UNEXPECTED", str(exc))

    def _error(self, code: str, message: str, extra: dict | None = None) -> dict[str, Any]:
        logger.error("[%s] %s: %s", self.name, code, message)
        result: dict[str, Any] = {
            "status": "error",
            "skill": self.name,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "error": {"code": code, "message": message},
        }
        if extra:
            result["data"] = extra
        return result
