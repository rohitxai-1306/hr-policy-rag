# Model gateway client (src/gateway/client.py)

One module, one function: `get_llm()` returns the chat model. Every part of the app that needs the model calls it, so the provider, timeout, retries and cache are decided in exactly one place and a later fallback provider is added here.

Why these choices:
- **No temperature is set.** Some reasoning-model families only accept their default temperature and reject any other value. Add `temperature=` only for a model that supports it.
- **Timeout and retries** are module constants. The library retries network errors, rate limits and server errors with backoff; wrong keys are not retried.
- **Reply cache:** a module-level in-memory cache is passed to the model, so the exact same conversation sent again is answered without a provider call. It empties on restart. Retrieved text is part of the prompt, so a changed document changes the key and is never served stale.
- **Creation does not call the provider;** the first call happens on `invoke`. A setup failure is logged once and raised as `LLMError`.
- Swap point: the model class (`AzureChatOpenAI` here) and the `settings.MODEL_*` names. Keep the shape.

```python
"""Gateway client: the one place the app connects to the chat model.

get_llm() returns a LangChain chat model that calls the chat model deployment
named in settings.yaml (MODEL_CHAT_DEPLOYMENT). The endpoint and API key come
from .env. Everything else in the app asks for the model here instead of building its own.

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


def get_llm() -> AzureChatOpenAI:
    """Return the app's chat model. Raises LLMError if it cannot be created.

    Creating the model does not call Azure yet; the first call happens when you invoke it.
    """
    try:
        llm = AzureChatOpenAI(
            azure_endpoint=settings.MODEL_ENDPOINT,
            api_key=settings.MODEL_API_KEY,
            api_version=settings.MODEL_API_VERSION,
            azure_deployment=settings.MODEL_CHAT_DEPLOYMENT,
            timeout=LLM_TIMEOUT_SECONDS,
            max_retries=LLM_MAX_RETRIES,
            cache=LLM_CACHE,
        )
    except Exception as error:  # a missing or invalid setting makes the library raise
        logger.error(
            "Could not create the chat model",
            extra={"event": "llm_client_failed", "deployment": settings.MODEL_CHAT_DEPLOYMENT},
        )
        raise LLMError("could not create the chat model") from error

    logger.info(
        "Created the chat model",
        extra={"event": "llm_client_ready", "deployment": settings.MODEL_CHAT_DEPLOYMENT},
    )
    return llm
```

Settings used: `MODEL_ENDPOINT`, `MODEL_API_KEY` (.env); `MODEL_API_VERSION`, `MODEL_CHAT_DEPLOYMENT` (settings.yaml).
