"""LangSmith tracing: switch it on from settings and log whether this run is traced.

LangChain sends a trace of every model call, tool call and agent step to LangSmith when the
LANGSMITH_TRACING environment variable is "true". Here that switch lives in settings.yaml
(langsmith.tracing), so this module copies it into the environment. The API key and the
endpoint already reach the environment from .env.

Runs go to the LangSmith project "<agent_id>-<agent_environment>" (settings.yaml langsmith
section), for example hr-policy-agent-local. Without a project name LangSmith uses "default".

Entry points call configure_tracing() once at start-up, before the first model call.
"""

import logging
import os

from langsmith.utils import get_env_var

from src.core.config import settings

logger = logging.getLogger(__name__)


def configure_tracing() -> bool:
    """Turn LangSmith tracing on when settings.yaml asks for it and a key is set.

    Returns True when tracing is on. Never raises: a run without tracing is still a good run.
    """
    if not settings.LANGSMITH_TRACING:
        logger.info("LangSmith tracing is off (langsmith.tracing is false in settings.yaml)", extra={"event": "tracing_off"})
        return False

    if not settings.LANGSMITH_API_KEY:
        logger.warning(
            "LangSmith tracing is wanted but LANGSMITH_API_KEY is not set, so it stays off",
            extra={"event": "tracing_off_no_key"},
        )
        return False

    project = f"{settings.LANGSMITH_AGENT_ID}-{settings.LANGSMITH_AGENT_ENVIRONMENT}"
    os.environ["LANGSMITH_TRACING"] = "true"
    os.environ["LANGSMITH_PROJECT"] = project
    get_env_var.cache_clear()  # the library remembers env values it has already read
    logger.info(
        "LangSmith tracing is on",
        extra={"event": "tracing_on", "project": project},
    )
    return True
