# Skill: tool-registry-skill

## 1. Name
`tool-registry-skill`

## 2. Description
Maintains an in-memory + persistent registry of all available tools (bash scripts, API endpoints, MCP tools). Supports register, unregister, list, and lookup operations. Dynamically discovers scripts on startup.

## 3. Purpose
Single source of truth for tool availability. Agents query this skill before calling mcp-tooling-skill to verify a tool exists, get its schema, and determine the correct execution path.

## 4. Inputs
```json
{
  "action": "register",         // register | unregister | list | lookup | discover
  "tool_name": "collect_cpu",
  "tool_spec": {
    "type": "bash_script",      // bash_script | mcp_tool | api_endpoint
    "path": "./scripts/collect_cpu.sh",
    "description": "Collects CPU metrics",
    "schema": { "inputs": {}, "outputs": {} }
  }
}
```

## 5. Outputs
```json
{
  "status": "ok",
  "skill": "tool-registry-skill",
  "data": {
    "action": "list",
    "tools": [
      {"name": "collect_cpu", "type": "bash_script", "description": "Collects CPU metrics"},
      {"name": "collect_ram", "type": "bash_script", "description": "Collects RAM metrics"}
    ],
    "count": 6
  }
}
```

## 6. Dependencies
- Python 3.10+
- pathlib

## 7. Tools Used
- File system (auto-discover scripts)

## 8. Execution Steps
1. On startup: auto-discover scripts/*.sh (register all as bash_script tools)
2. For register: add to in-memory registry + validate spec
3. For lookup: find and return tool spec
4. For list: return all registered tools

## 9. Error Handling Strategy
- Tool not found → TOOL_NOT_FOUND
- Duplicate register → overwrites (idempotent)
- Invalid spec → INVALID_SPEC

## 10. Example Usage
```python
from skills.tool_registry_skill.skill import ToolRegistrySkill
reg = ToolRegistrySkill()
reg.run({"action": "discover"})
tools = reg.run({"action": "list"})
spec = reg.run({"action": "lookup", "tool_name": "collect_cpu"})
```
