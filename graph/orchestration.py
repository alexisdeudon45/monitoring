"""
LangGraph orchestration graph for the monitoring pipeline.

Graph topology:
  START → collect_metrics → [parallel domain agents] → synthesize → END

State flows linearly; domain agents run via asyncio concurrency in collect_metrics.
"""
import asyncio
import logging
from typing import Any, TypedDict

from langgraph.graph import StateGraph, END

from skills.script_executor.skill import ScriptExecutorSkill
from skills.data_parser.skill import DataParserSkill
from skills.health_scoring_skill.skill import HealthScoringSkill
from skills.system_analyzer_skill.skill import SystemAnalyzerSkill

logger = logging.getLogger(__name__)

DOMAIN_SCRIPT_MAP = {
    "cpu": "collect_cpu",
    "ram": "collect_ram",
    "disk": "collect_disk",
    "gpu": "collect_gpu",
    "network": "collect_network",
    "security": "collect_security",
}

DOMAIN_AGENT_MAP = {
    "cpu": "agents.cpu_agent.run_cpu_agent",
    "ram": "agents.ram_agent.run_ram_agent",
    "disk": "agents.disk_agent.run_disk_agent",
    "gpu": "agents.gpu_agent.run_gpu_agent",
    "network": "agents.network_agent.run_network_agent",
    "security": "agents.security_agent.run_security_agent",
}


class MonitoringState(TypedDict):
    domains: list[str]
    raw_metrics: dict[str, Any]
    parsed_metrics: dict[str, Any]
    anomalies: dict[str, list[str]]
    domain_analyses: dict[str, Any]
    system_analysis: dict[str, Any]
    health_score: dict[str, Any]
    errors: dict[str, str]


def _import_agent(path: str):
    module_path, func_name = path.rsplit(".", 1)
    import importlib
    module = importlib.import_module(module_path)
    return getattr(module, func_name)


async def _collect_one(domain: str, executor: ScriptExecutorSkill, parser: DataParserSkill):
    script = DOMAIN_SCRIPT_MAP.get(domain)
    if not script:
        return domain, None, None, f"No script for domain: {domain}"

    exec_result = await asyncio.to_thread(executor.run, {"script": script})
    if exec_result["status"] != "ok":
        return domain, None, None, exec_result["error"]["message"]

    parse_result = await asyncio.to_thread(parser.run, {
        "raw": exec_result["data"]["stdout"],
        "domain": domain,
    })
    if parse_result["status"] != "ok":
        return domain, None, None, parse_result["error"]["message"]

    return domain, parse_result["data"]["parsed"], parse_result["data"]["anomalies"], None


async def _analyse_one(domain: str, metrics: dict, anomalies: list):
    agent_path = DOMAIN_AGENT_MAP.get(domain)
    if not agent_path:
        return domain, {"status": "error", "error": f"No agent for {domain}"}
    agent_fn = _import_agent(agent_path)
    result = await asyncio.to_thread(agent_fn, metrics, anomalies)
    return domain, result


# ─── Graph nodes ────────────────────────────────────────────────────────────

def node_collect_metrics(state: MonitoringState) -> MonitoringState:
    executor = ScriptExecutorSkill()
    parser = DataParserSkill()

    async def run_all():
        tasks = [_collect_one(d, executor, parser) for d in state["domains"]]
        return await asyncio.gather(*tasks)

    results = asyncio.run(run_all())

    raw: dict[str, Any] = {}
    parsed: dict[str, Any] = {}
    anomalies: dict[str, list] = {}
    errors: dict[str, str] = {}

    for domain, p_data, p_anomalies, err in results:
        if err:
            errors[domain] = err
            logger.warning("Collection failed for %s: %s", domain, err)
        else:
            parsed[domain] = p_data
            anomalies[domain] = p_anomalies or []

    return {**state, "parsed_metrics": parsed, "anomalies": anomalies, "errors": errors}


def node_run_domain_agents(state: MonitoringState) -> MonitoringState:
    async def run_all():
        tasks = [
            _analyse_one(d, state["parsed_metrics"][d], state["anomalies"].get(d, []))
            for d in state["parsed_metrics"]
        ]
        return await asyncio.gather(*tasks)

    results = asyncio.run(run_all())
    analyses = {domain: result for domain, result in results}
    return {**state, "domain_analyses": analyses}


def node_synthesize(state: MonitoringState) -> MonitoringState:
    analyses = state.get("domain_analyses", {})

    sys_result = SystemAnalyzerSkill().run({"domain_results": analyses})
    health_result = HealthScoringSkill().run({"domain_results": analyses})

    return {
        **state,
        "system_analysis": sys_result.get("data", {}),
        "health_score": health_result.get("data", {}),
    }


# ─── Build graph ─────────────────────────────────────────────────────────────

def _build_graph() -> StateGraph:
    graph = StateGraph(MonitoringState)
    graph.add_node("collect_metrics", node_collect_metrics)
    graph.add_node("run_domain_agents", node_run_domain_agents)
    graph.add_node("synthesize", node_synthesize)

    graph.set_entry_point("collect_metrics")
    graph.add_edge("collect_metrics", "run_domain_agents")
    graph.add_edge("run_domain_agents", "synthesize")
    graph.add_edge("synthesize", END)

    return graph.compile()


_COMPILED_GRAPH = None


def _get_graph():
    global _COMPILED_GRAPH
    if _COMPILED_GRAPH is None:
        _COMPILED_GRAPH = _build_graph()
    return _COMPILED_GRAPH


async def run_monitoring_pipeline(
    domains: list[str] | None = None,
) -> dict[str, Any]:
    if domains is None:
        domains = list(DOMAIN_SCRIPT_MAP.keys())

    initial_state: MonitoringState = {
        "domains": domains,
        "raw_metrics": {},
        "parsed_metrics": {},
        "anomalies": {},
        "domain_analyses": {},
        "system_analysis": {},
        "health_score": {},
        "errors": {},
    }

    graph = _get_graph()
    final_state = await asyncio.to_thread(graph.invoke, initial_state)

    return {
        "status": "ok",
        "domains_requested": domains,
        "domains_succeeded": list(final_state["parsed_metrics"].keys()),
        "domains_failed": list(final_state["errors"].keys()),
        "data": {
            "domain_analyses": final_state["domain_analyses"],
            "system_analysis": final_state["system_analysis"],
            "health_score": final_state["health_score"],
            "errors": final_state["errors"],
        },
    }
