import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from config import settings

logger = logging.getLogger(__name__)

# Module-level registry — shared across instances
_REGISTRY: dict[str, dict[str, Any]] = {}


class ToolRegistrySkill:
    """In-memory tool registry with auto-discovery from scripts directory."""

    name = "tool-registry-skill"

    ACTIONS = {"register", "unregister", "list", "lookup", "discover"}

    def __init__(self):
        if not _REGISTRY:
            self._discover_scripts()

    def run(self, inputs: dict[str, Any]) -> dict[str, Any]:
        action = inputs.get("action", "")
        if not action or action not in self.ACTIONS:
            return self._error("INVALID_ACTION", f"Action must be one of {self.ACTIONS}")

        try:
            if action == "discover":
                return self._do_discover()
            if action == "register":
                return self._register(inputs)
            if action == "unregister":
                return self._unregister(inputs)
            if action == "list":
                return self._list()
            if action == "lookup":
                return self._lookup(inputs)
        except Exception as exc:
            logger.exception("Registry error: %s", action)
            return self._error("REGISTRY_ERROR", str(exc))

    def _discover_scripts(self) -> None:
        scripts_dir = Path(settings.scripts_dir)
        if not scripts_dir.exists():
            return
        for script in scripts_dir.glob("collect_*.sh"):
            domain = script.stem.replace("collect_", "")
            tool_name = script.stem  # e.g. collect_cpu
            _REGISTRY[tool_name] = {
                "name": tool_name,
                "type": "bash_script",
                "path": str(script.resolve()),
                "description": f"Collects {domain.upper()} metrics",
                "domain": domain,
                "schema": {
                    "inputs": {"timeout_seconds": "int (optional, default 15)"},
                    "outputs": {"stdout": "JSON string with domain metrics"},
                },
            }
            logger.debug("Auto-registered tool: %s", tool_name)

    def _do_discover(self) -> dict[str, Any]:
        before = len(_REGISTRY)
        self._discover_scripts()
        after = len(_REGISTRY)
        return self._ok("discover", {
            "registered": after - before,
            "total": after,
        })

    def _register(self, inputs: dict[str, Any]) -> dict[str, Any]:
        tool_name = inputs.get("tool_name", "")
        spec = inputs.get("tool_spec", {})
        if not tool_name:
            return self._error("MISSING_INPUT", "'tool_name' is required")
        if not spec.get("type"):
            return self._error("INVALID_SPEC", "'tool_spec.type' is required")

        _REGISTRY[tool_name] = {**spec, "name": tool_name}
        logger.info("Tool registered: %s (%s)", tool_name, spec.get("type"))
        return self._ok("register", {"tool_name": tool_name, "message": "Registered"})

    def _unregister(self, inputs: dict[str, Any]) -> dict[str, Any]:
        tool_name = inputs.get("tool_name", "")
        if tool_name not in _REGISTRY:
            return self._error("TOOL_NOT_FOUND", f"Tool '{tool_name}' not registered")
        del _REGISTRY[tool_name]
        return self._ok("unregister", {"tool_name": tool_name, "message": "Removed"})

    def _list(self) -> dict[str, Any]:
        tools = [
            {
                "name": spec["name"],
                "type": spec.get("type"),
                "description": spec.get("description", ""),
            }
            for spec in _REGISTRY.values()
        ]
        return self._ok("list", {"tools": tools, "count": len(tools)})

    def _lookup(self, inputs: dict[str, Any]) -> dict[str, Any]:
        tool_name = inputs.get("tool_name", "")
        if not tool_name:
            return self._error("MISSING_INPUT", "'tool_name' is required")
        spec = _REGISTRY.get(tool_name)
        if not spec:
            return self._error("TOOL_NOT_FOUND", f"Tool '{tool_name}' not registered")
        return self._ok("lookup", {"tool": spec})

    def _ok(self, action: str, data: dict[str, Any]) -> dict[str, Any]:
        return {
            "status": "ok",
            "skill": self.name,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "data": {"action": action, **data},
        }

    def _error(self, code: str, message: str) -> dict[str, Any]:
        logger.error("[%s] %s: %s", self.name, code, message)
        return {
            "status": "error",
            "skill": self.name,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "error": {"code": code, "message": message},
        }
