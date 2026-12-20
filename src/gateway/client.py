"""Gateway client: the one place the app connects to the chat model.

get_llm() returns a LangChain chat model that calls the Azure OpenAI chat deployment
named in settings.yaml (AZURE_OPENAI_CHAT_DEPLOYMENT). The endpoint and API key come
from .env. Everything else in the app asks for the model here instead of building its own.

With reasoning.enabled in settings.yaml the model runs on the Responses API and returns a
reasoning summary too (see get_api_options).

No temperature is set on purpose: the gpt-5 family only accepts its default value and
rejects any other. Fallback to a second provider can be added in this module later.
"""

import logging

from langchain_core.caches import InMemoryCache
from langchain_openai import AzureChatOpenAI

from src.core.config import settings
from src.utils.exceptions import LLMError

logger = logging.getLogger(__name__)

# Seconds to wait for one model reply, and how many times the library retries a failed call
# (network errors, rate limits and server errors; wrong keys are not retried).
LLM_TIMEOUT_SECONDS = 60
LLM_MAX_RETRIES = 2

# Replies are remembered in memory: the exact same conversation sent again is answered without
# calling Azure. The cache is shared by every model made here and is empty after a restart.
LLM_CACHE = InMemoryCache()


def get_api_options() -> dict:
    """The settings that depend on whether the reasoning summary is switched on.

    Off: the normal chat API. On: the Azure Responses API, asked for a reasoning summary. The
    summary arrives as "reasoning" content blocks next to the answer text.
    """
    if not settings.REASONING_ENABLED:
        return {"api_version": settings.AZURE_OPENAI_API_VERSION}
    return {
        "api_version": settings.AZURE_OPENAI_RESPONSES_API_VERSION,
        "use_responses_api": True,
        "reasoning": {"effort": settings.REASONING_EFFORT, "summary": settings.REASONING_SUMMARY},
        "output_version": "v1",
    }


def get_llm() -> AzureChatOpenAI:
    """Return the app's chat model. Raises LLMError if it cannot be created.

    Creating the model does not call Azure yet; the first call happens when you invoke it.
    """
    try:
        llm = AzureChatOpenAI(
            azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
            api_key=settings.AZURE_OPENAI_API_KEY,
            azure_deployment=settings.AZURE_OPENAI_CHAT_DEPLOYMENT,
            timeout=LLM_TIMEOUT_SECONDS,
            max_retries=LLM_MAX_RETRIES,
            cache=LLM_CACHE,
            **get_api_options(),
        )
    except Exception as error:  # a missing or invalid setting makes the library raise
        logger.error(
            "Could not create the chat model",
            extra={"event": "llm_client_failed", "deployment": settings.AZURE_OPENAI_CHAT_DEPLOYMENT},
        )
        raise LLMError("could not create the chat model") from error

    logger.info(
        "Created the chat model",
        extra={"event": "llm_client_ready", "deployment": settings.AZURE_OPENAI_CHAT_DEPLOYMENT},
    )
    return llm
