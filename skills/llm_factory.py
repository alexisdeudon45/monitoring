"""
Fabrique LLM — Anthropic / Claude uniquement.
SDK officiel : anthropic >= 0.40  (pip install anthropic)
Wrapper CrewAI/LangChain : langchain-anthropic
"""
import logging
import os

logger = logging.getLogger(__name__)


def get_llm(model: str | None = None):
    """
    Retourne un ChatAnthropic compatible LangChain/CrewAI.
    Utilise le SDK officiel anthropic sous le capot.
    """
    try:
        from langchain_anthropic import ChatAnthropic
        import anthropic as _sdk  # noqa: F401 — vérifie que le SDK officiel est présent
    except ImportError:
        raise RuntimeError(
            "SDK Anthropic manquant : pip install anthropic langchain-anthropic"
        )

    from config import settings

    resolved_model = model or settings.anthropic_model
    api_key = settings.anthropic_api_key

    if not api_key:
        raise RuntimeError(
            "ANTHROPIC_API_KEY non définie. Ajoute-la dans .env"
        )

    logger.debug("LLM → %s (anthropic SDK v%s)", resolved_model, _sdk.__version__)

    return ChatAnthropic(
        model=resolved_model,
        api_key=api_key,
        temperature=0.1,
        max_tokens=4096,
    )


def check_connectivity() -> dict:
    """
    Vérifie la connectivité à l'API Anthropic via le SDK officiel
    et liste les modèles disponibles.
    """
    try:
        import anthropic
        from config import settings

        if not settings.anthropic_api_key:
            return {
                "status": "error",
                "error": "ANTHROPIC_API_KEY non définie dans .env",
                "sdk_version": anthropic.__version__,
            }

        client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        models_page = client.models.list()
        model_ids = [m.id for m in models_page]

        return {
            "status": "ok",
            "sdk_version": anthropic.__version__,
            "models": model_ids,
            "default_model": settings.anthropic_model,
        }

    except anthropic.AuthenticationError:
        return {"status": "error", "error": "Clé API invalide (401)"}
    except Exception as exc:
        return {"status": "error", "error": str(exc)}
