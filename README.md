# Multi-Agent Monitoring Platform

AI-powered system monitoring using **CrewAI** (agents), **LangGraph** (orchestration), **MCP** (tool integration), **FastAPI** (backend), and **Bash scripts** (data collection).

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         USER / CLIENT                           │
└──────────────────────────────┬──────────────────────────────────┘
                               │ HTTP REST
┌──────────────────────────────▼──────────────────────────────────┐
│                     FastAPI Backend (backend/api.py)            │
│   POST /monitor  GET /reports  GET /metrics  POST /schedule     │
└──────────────────────────────┬──────────────────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────────┐
│              LangGraph Orchestration (graph/orchestration.py)   │
│                                                                 │
│   [START] → collect_metrics → run_domain_agents → synthesize   │
│              (parallel)         (parallel)            │         │
└───────────────────┬─────────────────┬─────────────────┘         │
                    │                 │                            │
        ┌───────────▼───────┐ ┌──────▼──────────────┐            │
        │  script-executor  │ │   CrewAI Agents      │            │
        │  data-parser      │ │   cpu / ram / disk   │            │
        │  (CORE skills)    │ │   gpu / net / sec    │            │
        └───────────┬───────┘ └──────┬───────────────┘            │
                    │                │                            │
        ┌───────────▼────────────────▼───────────────┐            │
        │            Analysis Skills                  │            │
        │  cpu-analysis  ram-analysis  disk-analysis  │            │
        │  gpu-analysis  network-analysis  security   │            │
        └───────────────────┬────────────────────────┘            │
                            │                                      │
        ┌───────────────────▼────────────────────────┐            │
        │         Intelligence Layer                  │            │
        │   system-analyzer-skill                     │            │
        │   health-scoring-skill                      │            │
        └───────────────────┬────────────────────────┘            │
                            │                                      │
        ┌───────────────────▼────────────────────────┐            │
        │          Backend Skills                     │            │
        │   database-manager → SQLite/Postgres        │            │
        │   scheduler → APScheduler cron jobs         │            │
        └────────────────────────────────────────────┘            │
                                                                   │
        ┌──────────────────────────────────────────────────────────┘
        │         MCP Layer
        │   mcp-tooling-skill (HTTP transport + script fallback)
        │   tool-registry-skill (auto-discovery + CRUD)
        └──────────────────────────────────────────────────────────
```

### Data Flow

1. **User** sends `POST /monitor` → FastAPI validates request
2. **LangGraph** runs `collect_metrics` node in parallel for all domains
3. For each domain: `script-executor` runs `collect_*.sh` → `data-parser` validates output
4. **LangGraph** runs `run_domain_agents` node — each CrewAI domain agent calls its analysis skill
5. **`synthesize`** node runs `system-analyzer-skill` (cross-domain correlation) + `health-scoring-skill` (composite score)
6. Result persisted via `database-manager-skill`, returned as JSON

---

## Folder Structure

```
monitoring/
├── main.py                      # Entry point: uvicorn server
├── requirements.txt
├── .env.example
│
├── config/
│   └── settings.py              # Pydantic settings (env-driven)
│
├── scripts/                     # Bash data collectors
│   ├── collect_cpu.sh
│   ├── collect_ram.sh
│   ├── collect_disk.sh
│   ├── collect_gpu.sh
│   ├── collect_network.sh
│   └── collect_security.sh
│
├── skills/
│   ├── _base_analysis.py        # Shared CrewAI base for domain skills
│   │
│   ├── script_executor/         # CORE: run bash scripts
│   ├── data_parser/             # CORE: parse + validate output
│   ├── monitoring_orchestrator/ # CORE: parallel domain dispatch
│   │
│   ├── cpu_analysis_skill/      # AGENT: CPU expert
│   ├── ram_analysis_skill/      # AGENT: Memory expert
│   ├── disk_analysis_skill/     # AGENT: Storage expert
│   ├── gpu_analysis_skill/      # AGENT: GPU expert
│   ├── network_analysis_skill/  # AGENT: Network expert
│   ├── security_analysis_skill/ # AGENT: Security expert
│   │
│   ├── system_analyzer_skill/   # INTELLIGENCE: cross-domain correlation
│   ├── health_scoring_skill/    # INTELLIGENCE: weighted composite score
│   │
│   ├── database_manager_skill/  # BACKEND: SQLAlchemy DB operations
│   ├── api_handler_skill/       # BACKEND: HTTP-decoupled route logic
│   ├── scheduler_skill/         # BACKEND: APScheduler cron management
│   │
│   ├── mcp_tooling_skill/       # MCP: tool execution via HTTP
│   └── tool_registry_skill/     # MCP: tool discovery + registry
│
├── agents/                      # Thin CrewAI agent wrappers
│   ├── base_agent.py
│   ├── cpu_agent.py
│   ├── ram_agent.py
│   ├── disk_agent.py
│   ├── gpu_agent.py
│   ├── network_agent.py
│   ├── security_agent.py
│   └── system_agent.py
│
├── graph/
│   └── orchestration.py         # LangGraph state machine
│
├── backend/
│   ├── api.py                   # FastAPI routes
│   ├── models.py                # SQLAlchemy ORM models
│   └── database.py              # Async DB engine + session
│
└── tests/
    ├── test_core_skills.py
    └── test_registry.py
```

---

## Installation

### Requirements
- Python 3.10+
- Linux (scripts use `/proc`, `ss`, `ip`, optional: `nvidia-smi`, `sensors`)
- `bc`, `awk`, `ss`, `ip`, `dig` (standard on most distros)

### 1. Clone and enter the project

```bash
git clone <your-repo-url>
cd monitoring
```

### 2. Create and activate virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment

```bash
cp .env.example .env
# Edit .env and set OPENAI_API_KEY
nano .env
```

### 5. Make scripts executable

```bash
chmod +x scripts/*.sh
```

---

## Running the Backend

```bash
# Development (auto-reload)
python main.py

# Production
uvicorn backend.api:app --host 0.0.0.0 --port 8000 --workers 4
```

The API will be available at `http://localhost:8000`.

Interactive docs: `http://localhost:8000/docs`

---

## Running Agents Directly (CLI)

```bash
# Run a single domain analysis
python -c "
from skills.monitoring_orchestrator.skill import MonitoringOrchestratorSkill
import json
result = MonitoringOrchestratorSkill().run({'domains': ['cpu', 'ram']})
print(json.dumps(result, indent=2))
"

# Run health scoring on mock data
python -c "
from skills.health_scoring_skill.skill import HealthScoringSkill
import json
result = HealthScoringSkill().run({'domain_results': {
    'cpu': {'health_score': 85, 'status': 'healthy'},
    'ram': {'health_score': 45, 'status': 'warning'},
    'security': {'health_score': 20, 'status': 'critical'},
}})
print(json.dumps(result, indent=2))
"
```

---

## Running Tests

```bash
pytest tests/ -v
```

---

## Example API Usage

### Run a full monitoring cycle

```bash
curl -X POST http://localhost:8000/monitor \
  -H "Content-Type: application/json" \
  -d '{"domains": ["cpu", "ram", "disk", "security"]}'
```

**Response:**
```json
{
  "status": "ok",
  "domains_requested": ["cpu", "ram", "disk", "security"],
  "domains_succeeded": ["cpu", "ram", "disk", "security"],
  "domains_failed": [],
  "data": {
    "domain_analyses": {
      "cpu": {"status": "healthy", "health_score": 88, "insights": "..."},
      "security": {"status": "warning", "health_score": 65, "insights": "..."}
    },
    "system_analysis": {
      "overall_status": "warning",
      "cross_domain_insights": "...",
      "priority_actions": ["..."]
    },
    "health_score": {
      "overall_score": 74.2,
      "grade": "C",
      "status": "healthy"
    }
  }
}
```

### List recent reports

```bash
curl "http://localhost:8000/reports?limit=5"
```

### Get a specific report

```bash
curl "http://localhost:8000/reports/42"
```

### Get domain metrics history

```bash
curl "http://localhost:8000/metrics/cpu?limit=10"
```

### Create a scheduled monitoring task

```bash
curl -X POST http://localhost:8000/schedule \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Full check every 5 minutes",
    "cron_expression": "*/5 * * * *",
    "domains": ["cpu", "ram", "disk", "gpu", "network", "security"]
  }'
```

### List scheduled tasks

```bash
curl http://localhost:8000/schedule
```

### Health check

```bash
curl http://localhost:8000/health
```

---

## Skills Explanation

| Skill | Category | Purpose |
|-------|----------|---------|
| `script_executor` | CORE | Runs bash collection scripts, captures stdout |
| `data_parser` | CORE | Parses + validates JSON output, detects anomalies |
| `monitoring_orchestrator` | CORE | Parallel domain dispatch coordinator |
| `cpu_analysis_skill` | AGENT | CPU usage, thermal, frequency, context-switch analysis |
| `ram_analysis_skill` | AGENT | RAM pressure, swap storm, OOM risk detection |
| `disk_analysis_skill` | AGENT | Filesystem fullness, inode exhaustion, I/O saturation |
| `gpu_analysis_skill` | AGENT | GPU thermal throttle, VRAM saturation, power limits |
| `network_analysis_skill` | AGENT | Packet errors, connection leaks, DNS degradation |
| `security_analysis_skill` | AGENT | Brute-force detection, port exposure, firewall gaps |
| `system_analyzer_skill` | INTELLIGENCE | Cross-domain correlation and root cause analysis |
| `health_scoring_skill` | INTELLIGENCE | Weighted composite health score (0-100, grade A-F) |
| `database_manager_skill` | BACKEND | SQLAlchemy async CRUD for metrics + reports |
| `api_handler_skill` | BACKEND | HTTP-decoupled route logic (testable without server) |
| `scheduler_skill` | BACKEND | APScheduler cron job management |
| `mcp_tooling_skill` | MCP | MCP HTTP transport with script-executor fallback |
| `tool_registry_skill` | MCP | Auto-discovery + runtime tool registry |

### Health Score Weights

| Domain | Weight | Rationale |
|--------|--------|-----------|
| Security | 25% | Breaches are catastrophic |
| CPU | 20% | Core compute resource |
| RAM | 20% | Core memory resource |
| Network | 15% | Service connectivity |
| Disk | 10% | Storage persistence |
| GPU | 10% | Optional accelerator |

Each **critical** domain reduces the final score by an additional **-10 points**.

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | — | Required for LLM-powered analysis |
| `OPENAI_MODEL` | `gpt-4o-mini` | Model for CrewAI agents |
| `DATABASE_URL` | `sqlite+aiosqlite:///./monitoring.db` | SQLAlchemy async URL |
| `API_HOST` | `0.0.0.0` | Bind address |
| `API_PORT` | `8000` | Bind port |
| `SCRIPTS_DIR` | `./scripts` | Path to collection scripts |
| `POLL_INTERVAL_SECONDS` | `30` | Default scheduler interval |
| `MCP_SERVER_URL` | `http://localhost:8001` | External MCP server URL |
| `LOG_LEVEL` | `INFO` | Python logging level |

---

## Extending the System

### Add a new domain (e.g. `temperature`)

1. Create `scripts/collect_temperature.sh`
2. Add `"temperature"` to `DOMAIN_SCRIPT_MAP` in `graph/orchestration.py` and `monitoring_orchestrator/skill.py`
3. Add `REQUIRED_FIELDS["temperature"]` and `ANOMALY_THRESHOLDS["temperature"]` in `data_parser/utils.py`
4. Create `skills/temperature_analysis_skill/` extending `BaseAnalysisSkill`
5. Create `agents/temperature_agent.py`
6. Add to `DOMAIN_WEIGHTS` in `health_scoring_skill/skill.py`

### Add a new MCP tool

```python
from skills.tool_registry_skill.skill import ToolRegistrySkill
ToolRegistrySkill().run({
    "action": "register",
    "tool_name": "my_custom_tool",
    "tool_spec": {
        "type": "mcp_tool",
        "description": "Does something useful",
        "schema": {"inputs": {}, "outputs": {}},
    }
})
```

---

## Future Improvements

- [ ] **Streaming responses** — Server-Sent Events for real-time monitoring updates
- [ ] **Alert webhooks** — Notify Slack/PagerDuty when health score drops below threshold
- [ ] **Multi-host support** — SSH-based remote script execution for fleet monitoring
- [ ] **Prometheus exporter** — Expose metrics in Prometheus format for Grafana
- [ ] **LLM caching** — Cache CrewAI analysis for identical metric signatures
- [ ] **Anomaly ML model** — Replace heuristic thresholds with trained anomaly detector
- [ ] **Web dashboard** — React frontend with live health score gauges
- [ ] **Docker compose** — Container stack with Postgres, Redis (job queue), and Nginx
- [ ] **RBAC** — Role-based access for API endpoints
- [ ] **Trace correlation** — OpenTelemetry spans across the agent pipeline
