import logging
from datetime import datetime, timezone
from typing import Any

import httpx

from config import settings

logger = logging.getLogger(__name__)

MCP_CALL_ENDPOINT = "/mcp/call"
MCP_SCHEMA_ENDPOINT = "/mcp/schema"


class McpToolingSkill:
    """Execute MCP tools via HTTP transport with script-executor fallback."""

    name = "mcp-tooling-skill"

    def run(self, inputs: dict[str, Any]) -> dict[str, Any]:
        tool_name = inputs.get("tool_name", "")
        arguments = inputs.get("arguments", {})
        server_url = inputs.get("mcp_server_url", settings.mcp_server_url).rstrip("/")

        if not tool_name:
            return self._error("MISSING_INPUT", "'tool_name' is required")

        # Try MCP server first
        try:
            result = self._call_mcp(server_url, tool_name, arguments)
            return result
        except (httpx.ConnectError, httpx.TimeoutException) as exc:
            logger.warning("MCP server unavailable: %s. Falling back to script-executor.", exc)
            return self._fallback(tool_name, arguments)
        except Exception as exc:
            logger.exception("MCP call failed for tool: %s", tool_name)
            return self._error("MCP_ERROR", str(exc))

    def _call_mcp(self, server_url: str, tool_name: str, arguments: dict) -> dict[str, Any]:
        import time
        start = time.monotonic()

        with httpx.Client(timeout=settings.mcp_timeout_seconds) as client:
            response = client.post(
                f"{server_url}{MCP_CALL_ENDPOINT}",
                json={"tool": tool_name, "arguments": arguments},
            )
            response.raise_for_status()

        duration_ms = int((time.monotonic() - start) * 1000)
        data = response.json()

        return {
            "status": "ok",
            "skill": self.name,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "data": {
                "tool_name": tool_name,
                "result": data,
                "duration_ms": duration_ms,
                "transport": "mcp_http",
            },
        }

    def _fallback(self, tool_name: str, arguments: dict) -> dict[str, Any]:
        """Fallback: map tool_name to script name and use script-executor."""
        from skills.script_executor.skill import ScriptExecutorSkill

        script_name = tool_name.replace("-", "_")
        logger.info("MCP fallback: executing script '%s'", script_name)
        result = ScriptExecutorSkill().run({"script": script_name, **arguments})

        if result["status"] == "ok":
            result["data"]["transport"] = "script_fallback"
            result["data"]["tool_name"] = tool_name
        return result

    def _error(self, code: str, message: str) -> dict[str, Any]:
        logger.error("[%s] %s: %s", self.name, code, message)
        return {
            "status": "error",
            "skill": self.name,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "error": {"code": code, "message": message},
        }
