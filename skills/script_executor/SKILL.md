# Skill: script-executor

## 1. Name
`script-executor`

## 2. Description
Executes a named bash collection script and returns its raw stdout as a string. Handles timeouts, permission errors, and missing scripts gracefully.

## 3. Purpose
Provides the lowest-level I/O layer of the monitoring pipeline. Every domain metric collection starts here. No analysis is performed — pure execution and output capture.

## 4. Inputs
```json
{
  "script": "collect_cpu",        // script filename without .sh extension (required)
  "scripts_dir": "./scripts",     // override base directory (optional)
  "timeout_seconds": 15,          // max execution time (optional, default 15)
  "env": {}                       // additional env vars to inject (optional)
}
```

## 5. Outputs
```json
{
  "status": "ok",
  "skill": "script-executor",
  "timestamp": "2026-04-23T10:00:00Z",
  "data": {
    "script": "collect_cpu",
    "stdout": "{\"timestamp\":\"...\",\"domain\":\"cpu\",...}",
    "stderr": "",
    "exit_code": 0,
    "duration_ms": 120
  }
}
```

## 6. Dependencies
- Python 3.10+
- subprocess (stdlib)
- pathlib (stdlib)

## 7. Tools Used
- Bash scripts in `./scripts/collect_*.sh`

## 8. Execution Steps
1. Resolve absolute path to script (`<scripts_dir>/<script>.sh`)
2. Validate script exists and is executable
3. Spawn subprocess with timeout, capture stdout/stderr
4. Return structured result including duration

## 9. Error Handling Strategy
- `FileNotFoundError` → status: error, code: SCRIPT_NOT_FOUND
- Timeout → terminate subprocess, status: error, code: TIMEOUT
- Non-zero exit → status: error, code: EXEC_FAILED, stderr included
- Permission denied → status: error, code: PERMISSION_DENIED

## 10. Example Usage
```python
from skills.script_executor.skill import ScriptExecutorSkill
skill = ScriptExecutorSkill()
result = skill.run({"script": "collect_cpu"})
print(result["data"]["stdout"])
```
