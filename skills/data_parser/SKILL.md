# Skill: data-parser

## 1. Name
`data-parser`

## 2. Description
Parses raw stdout from collection scripts into validated, domain-typed Python dicts. Validates required fields per domain, normalises units, and flags anomalous values.

## 3. Purpose
Bridge between raw script output and analysis agents. Ensures agents always receive clean, typed data rather than raw strings.

## 4. Inputs
```json
{
  "raw": "{\"timestamp\":\"...\",\"domain\":\"cpu\",...}",  // raw stdout from script-executor
  "domain": "cpu"   // expected domain for validation (required)
}
```

## 5. Outputs
```json
{
  "status": "ok",
  "skill": "data-parser",
  "timestamp": "2026-04-23T10:00:00Z",
  "data": {
    "domain": "cpu",
    "parsed": { ... },          // validated + normalised fields
    "warnings": [],             // non-fatal issues (missing optional fields, etc.)
    "anomalies": []             // values outside expected ranges
  }
}
```

## 6. Dependencies
- Python 3.10+
- json (stdlib)

## 7. Tools Used
- Domain schema definitions in `utils.py`

## 8. Execution Steps
1. JSON-parse raw string
2. Extract and validate `domain` field matches expected
3. Run domain-specific field validation via schema
4. Normalise units (KB→MB, percent clamping 0-100)
5. Flag anomalies (CPU>95%, RAM>90%, disk>85%, etc.)
6. Return parsed dict with warnings and anomalies lists

## 9. Error Handling Strategy
- Invalid JSON → PARSE_ERROR
- Domain mismatch → DOMAIN_MISMATCH
- Missing required field → VALIDATION_ERROR with field name

## 10. Example Usage
```python
from skills.data_parser.skill import DataParserSkill
skill = DataParserSkill()
result = skill.run({"raw": stdout, "domain": "cpu"})
parsed = result["data"]["parsed"]
```
