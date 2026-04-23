# Skill: mcp-tooling-skill

## 1. Name
`mcp-tooling-skill`

## 2. Description
Executes tools registered in the MCP tool registry via HTTP. Provides a unified interface for agents to call external tools (bash scripts, API endpoints, ML models) without knowing their implementation details.

## 3. Purpose
Bridges CrewAI agents to the MCP protocol. Agents call this skill with a tool name and arguments; the skill resolves the tool via tool-registry-skill, executes it, and returns structured results.

## 4. Inputs
```json
{
  "tool_name": "collect_cpu",
  "arguments": {"timeout_seconds": 10},
  "mcp_server_url": "http://localhost:8001"  // optional override
}
```

## 5. Outputs
```json
{
  "status": "ok",
  "skill": "mcp-tooling-skill",
  "data": {
    "tool_name": "collect_cpu",
    "result": { ... },
    "duration_ms": 85,
    "transport": "http"
  }
}
```

## 6. Dependencies
- httpx (async HTTP)
- tool-registry-skill

## 7. Tools Used
- MCP server (HTTP transport)
- tool-registry-skill for tool resolution

## 8. Execution Steps
1. Look up tool in registry (tool-registry-skill)
2. Resolve MCP server URL
3. POST tool call to MCP endpoint
4. Parse MCP response
5. Return structured result

## 9. Error Handling Strategy
- Tool not in registry → TOOL_NOT_FOUND
- MCP server unreachable → MCP_UNAVAILABLE (fallback to script-executor)
- HTTP timeout → TIMEOUT

## 10. Example Usage
```python
from skills.mcp_tooling_skill.skill import McpToolingSkill
result = McpToolingSkill().run({"tool_name": "collect_cpu", "arguments": {}})
```
