# Skill: database-manager-skill

## 1. Name
`database-manager-skill`

## 2. Description
Provides all database persistence operations for the monitoring platform: save snapshots, save analysis results, save system reports, and query historical data. Uses SQLAlchemy with async SQLite/Postgres.

## 3. Purpose
Single point of DB access. Prevents SQL injection, manages transactions, and provides clean query interfaces for the API layer.

## 4. Inputs
```json
{
  "action": "save_report",        // save_report | save_metrics | list_reports | get_report | get_metrics
  "report": { ... },              // for save_report
  "domain": "cpu",               // for get_metrics, save_metrics
  "limit": 20,                   // for list/query operations
  "offset": 0,
  "report_id": 42                // for get_report
}
```

## 5. Outputs
```json
{
  "status": "ok",
  "skill": "database-manager-skill",
  "data": {
    "action": "save_report",
    "id": 42,
    "message": "Report saved"
  }
}
```

## 6. Dependencies
- sqlalchemy, aiosqlite
- backend/database.py
- backend/models.py

## 7. Tools Used
- SQLAlchemy ORM
- SQLite (default) or Postgres (DATABASE_URL)

## 8. Execution Steps
1. Validate action and required inputs
2. Open async DB session
3. Execute ORM operation
4. Commit and return result

## 9. Error Handling Strategy
- Invalid action → ACTION_NOT_FOUND
- DB errors → DB_ERROR with message
- Not found (get_report) → NOT_FOUND

## 10. Example Usage
```python
from skills.database_manager_skill.skill import DatabaseManagerSkill
db = DatabaseManagerSkill()
db.run({"action": "save_report", "report": {...}})
db.run({"action": "list_reports", "limit": 10})
```
