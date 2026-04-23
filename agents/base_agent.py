"""Shared utilities for domain-specific CrewAI agents."""
from typing import Any
from crewai import Agent
from skills.llm_factory import get_llm


def make_llm():
    return get_llm()  # openai ou anthropic selon LLM_PROVIDER


def make_agent(role: str, goal: str, backstory: str) -> Agent:
    return Agent(
        role=role,
        goal=goal,
        backstory=backstory,
        llm=make_llm(),
        verbose=False,
        allow_delegation=False,
    )


def agent_result(domain: str, skill_result: dict[str, Any]) -> dict[str, Any]:
    """Wrap a skill result as an agent output."""
    if skill_result.get("status") == "ok":
        return {
            "domain": domain,
            "status": "ok",
            **skill_result.get("data", {}),
        }
    return {
        "domain": domain,
        "status": "error",
        "error": skill_result.get("error", {}),
    }
