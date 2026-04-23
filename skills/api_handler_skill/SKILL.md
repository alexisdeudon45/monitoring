# Skill: api-handler-skill

## 1. Name
`api-handler-skill`

## 2. Description
Wraps FastAPI route logic into a callable skill. Validates incoming HTTP request data, dispatches to the appropriate pipeline or DB operation, and formats HTTP-ready responses with correct status codes.

## 3. Purpose
Decouples HTTP-layer logic from pipeline logic. Enables the same request-handling code to be tested without an HTTP server and reused in non-HTTP contexts (CLI, scheduler, tests).

## 4. Inputs
```json
{
  "route": "monitor",            // monitor | reports | report | metrics | schedule
  "method": "POST",
  "body": { "domains": ["cpu", "ram"] },
  "path_params": { "report_id": 42 },
  "query_params": { "limit": 10, "offset": 0 }
}
```

## 5. Outputs
```json
{
  "status": "ok",
  "skill": "api-handler-skill",
  "http_status": 200,
  "data": { ... }
}
```

## 6. Dependencies
- monitoring-orchestrator-skill
- database-manager-skill
- scheduler-skill

## 7. Tools Used
- FastAPI (HTTP layer, see backend/api.py)

## 8. Execution Steps
1. Parse and validate route + method
2. Extract and validate body/query/path params
3. Dispatch to appropriate skill
4. Map result to HTTP status code
5. Return response dict

## 9. Error Handling Strategy
- Invalid route → 404
- Missing required params → 422
- Pipeline error → 500

## 10. Example Usage
```python
from skills.api_handler_skill.skill import ApiHandlerSkill
result = ApiHandlerSkill().run({"route": "monitor", "method": "POST", "body": {"domains": ["cpu"]}})
```
