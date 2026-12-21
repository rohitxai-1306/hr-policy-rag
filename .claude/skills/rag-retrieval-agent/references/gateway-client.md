# Model gateway client (src/gateway/client.py)

One module, three module-level objects: `model_list` (the models), `router` (a LiteLLM Router that retries and falls back) and `llm` (the LangChain chat model that goes through the router). Every part of the app imports `llm`, so the provider, timeout, retries, fallback and cache are decided in exactly one place.

Why these choices:
- **Two models, one alias each.** `"main"` is the primary deployment, `"backup"` is a second provider used only when `"main"` keeps failing (`fallbacks=[{"main": ["backup"]}]`). Swap the model strings and the `settings.*` names; keep the shape.
- **No temperature is set.** Some reasoning-model families only accept their default temperature and reject any other value. Add `temperature=` on `llm` only for a model that supports it.
- **Timeout and retries** live on the `Router` (`timeout`, `num_retries`) and come from settings.yaml. After the retries are used up the router switches to the backup.
- **Reasoning summary:** when enabled, `"main"` uses the Azure Responses API (`azure/responses/<deployment>` and its newer `api_version`) and `llm` passes `model_kwargs={"reasoning": {...}}`. Off: plain `azure/<deployment>`.
- **`base_model`** on the Azure entry lets LiteLLM look up the model info; without it LiteLLM logs an ERROR line on every start.
- **Reply cache:** a module-level in-memory cache is passed to `llm`, so the exact same conversation sent again is answered without a provider call. It empties on restart. When testing the fallback, use a different prompt each time, or the cache answers instead of the model.
- **Every `Router` and `ChatLiteLLMRouter` parameter can be written out** at its default so the options are visible (this project does). One trap: `streaming=False` on `ChatLiteLLMRouter` turns token streaming off, so leave `streaming` out.
- **Building does not call a provider;** the first call happens on `invoke`. There is no `LLMError` wrapper here: a bad setting raises the library's own error when the module is first imported.

```python
"""Gateway client: the one place the app connects to the chat model.

`llm` is a chat model that goes through a LiteLLM router (the LLM gateway). The router tries the
primary deployment ("main") first. If that keeps failing, it uses the backup model ("backup").
Keys and endpoints come from .env.

No temperature is set on purpose: the gpt-5 family only accepts its default.
"""

import litellm
from langchain_core.caches import InMemoryCache
from langchain_litellm import ChatLiteLLMRouter
from litellm import Router

from src.core.config import settings

litellm.suppress_debug_info = True  # no "Give Feedback / Get Help" banners in the terminal

# The same question asked again is answered from memory, without calling the model.
LLM_CACHE = InMemoryCache()

model_list = [
    {
        "model_name": "main",  # used first
        "litellm_params": {
            "model": (
                f"azure/responses/{settings.MODEL_CHAT_DEPLOYMENT}"
                if settings.REASONING_ENABLED
                else f"azure/{settings.MODEL_CHAT_DEPLOYMENT}"
            ),
            "base_model": f"azure/{settings.MODEL_CHAT_DEPLOYMENT}",  # lets LiteLLM look up the model info
            "api_base": settings.MODEL_ENDPOINT,
            "api_key": settings.MODEL_API_KEY,
            "api_version": (
                settings.MODEL_RESPONSES_API_VERSION
                if settings.REASONING_ENABLED
                else settings.MODEL_API_VERSION
            ),
        },
    },
    {
        "model_name": "backup",  # used only if "main" keeps failing
        "litellm_params": {
            "model": f"openrouter/{settings.LLM_FALLBACK_MODEL}",
            "api_base": settings.OPENROUTER_BASE_URL,
            "api_key": settings.OPENROUTER_API_KEY,
        },
    },
]

router = Router(
    model_list=model_list,
    fallbacks=[{"main": ["backup"]}],  # when "main" fails for good, use "backup"
    num_retries=settings.LLM_MAX_RETRIES,  # tried again this many times before using the backup
    timeout=settings.LLM_TIMEOUT_SECONDS,  # seconds to wait for one reply
)

llm = ChatLiteLLMRouter(
    router=router,
    model_name="main",
    model_kwargs=(
        {"reasoning": {"effort": settings.REASONING_EFFORT, "summary": settings.REASONING_SUMMARY}}
        if settings.REASONING_ENABLED
        else {}
    ),
    cache=LLM_CACHE,
)
```

Settings used: `MODEL_ENDPOINT`, `MODEL_API_KEY`, `OPENROUTER_API_KEY` (.env); `MODEL_API_VERSION`, `MODEL_RESPONSES_API_VERSION`, `MODEL_CHAT_DEPLOYMENT`, `OPENROUTER_BASE_URL`, `LLM_FALLBACK_MODEL`, `LLM_MAX_RETRIES`, `LLM_TIMEOUT_SECONDS`, `REASONING_*` (settings.yaml).

Packages: `litellm`, `langchain-litellm`.
