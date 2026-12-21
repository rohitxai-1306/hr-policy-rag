"""Gateway client: the one place the app connects to the chat model.

`llm` is a chat model that goes through a LiteLLM router (the LLM gateway). The router tries the
Azure OpenAI deployment ("main") first. If that keeps failing, it uses the OpenRouter model from
settings.yaml ("backup"). Keys and endpoints come from .env.

With reasoning.enabled in settings.yaml, "main" runs on the Azure Responses API, which can return a
reasoning summary. No temperature is set on purpose: the gpt-5 family only accepts its default.
"""

import logging
import os

# Use LiteLLM's built-in price list. Without this it downloads one from GitHub at start-up, which
# can take 20 seconds when GitHub is slow, and we do not use prices. Must be set before litellm is imported.
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")

import litellm  # noqa: E402
from langchain_core.caches import InMemoryCache  # noqa: E402
from langchain_litellm import ChatLiteLLMRouter  # noqa: E402
from litellm import Router  # noqa: E402

from src.core.config import settings  # noqa: E402

litellm.suppress_debug_info = True  # no "Give Feedback / Get Help" banners in the terminal
for name in ("LiteLLM", "LiteLLM Router", "LiteLLM Proxy"):
    logging.getLogger(name).setLevel(logging.WARNING)  # hide the "200 OK" line LiteLLM prints for every call

# The same question asked again is answered from memory, without calling the model.
LLM_CACHE = InMemoryCache()

model_list = [
    {
        "model_name": "main",  # used first
        "litellm_params": {
            "model": (
                f"azure/responses/{settings.AZURE_OPENAI_CHAT_DEPLOYMENT}"
                if settings.REASONING_ENABLED
                else f"azure/{settings.AZURE_OPENAI_CHAT_DEPLOYMENT}"
            ),
            "base_model": f"azure/{settings.AZURE_OPENAI_CHAT_DEPLOYMENT}",  # lets LiteLLM look up the model info
            "api_base": settings.AZURE_OPENAI_ENDPOINT,
            "api_key": settings.AZURE_OPENAI_API_KEY,
            "api_version": (
                settings.AZURE_OPENAI_RESPONSES_API_VERSION
                if settings.REASONING_ENABLED
                else settings.AZURE_OPENAI_API_VERSION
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
    # --- retries, timeouts and fallbacks ---
    num_retries=settings.LLM_MAX_RETRIES,  # tried again this many times before using the backup
    timeout=settings.LLM_TIMEOUT_SECONDS,  # seconds to wait for one reply
    stream_timeout=None,  # separate timeout for streamed replies (None = same as timeout)
    fallbacks=[{"main": ["backup"]}],  # when "main" fails for good, use "backup"
    default_fallbacks=None,  # fallback for every model that has no entry above
    max_fallbacks=None,  # most fallbacks tried for one call (None = library default)
    context_window_fallbacks=[],  # used when the prompt is too long for the model
    content_policy_fallbacks=[],  # used when the model refuses on content policy
    fallback_on_unsupported_params=True,  # retry on a fallback when a parameter is unsupported
    retry_after=0,  # seconds to wait before a retry
    retry_policy=None,  # different retry counts per error type
    model_group_retry_policy={},  # retry policy per model name
    # --- cooldowns and routing ---
    allowed_fails=None,  # failures in a minute before a model is paused
    allowed_fails_policy=None,  # allowed failures per error type
    cooldown_time=None,  # seconds a failing model is paused
    disable_cooldowns=None,  # True = never pause a model
    routing_strategy="simple-shuffle",  # how a call picks between models of the same name
    routing_strategy_args={},  # extra options for the routing strategy
    routing_groups=None,
    optional_pre_call_checks=None,
    enable_pre_call_checks=False,  # skip models whose context window is too small
    model_group_alias={},  # extra names that point to a model name
    default_priority=None,
    dynamic_queue=None,
    polling_interval=None,
    # --- tags ---
    enable_tag_filtering=False,
    tag_filtering_match_any=True,
    tag_routing_prefix="",
    # --- defaults applied to every model ---
    default_litellm_params=None,
    default_max_parallel_requests=None,
    client_ttl=3600,  # seconds a cached HTTP client is kept
    # --- router cache (needs Redis only if redis_* is set) ---
    cache_responses=False,
    cache_kwargs={},
    caching_groups=None,
    redis_url=None,
    redis_host=None,
    redis_port=None,
    redis_password=None,
    redis_db=None,
    # --- health checks, affinity, budgets ---
    enable_health_check_routing=False,
    health_check_staleness_threshold=None,
    health_check_ignore_transient_errors=False,
    background_health_check_model_groups=None,
    deployment_affinity_ttl_seconds=3600,
    model_group_affinity_config=None,
    session_affinity_repin_on_failover=False,
    enable_weighted_failover=False,
    enable_mid_stream_fallback_continuation=False,
    fallback_access_check=None,
    fallback_budget_check=None,
    fallback_rate_limit_check=None,
    provider_budget_config=None,
    ignore_invalid_deployments=False,
    enable_cross_model_group_collision_check=None,
    auto_router_capability_limit=None,
    # --- extras ---
    assistants_config=None,
    search_tools=None,
    guardrail_list=None,
    plugins=None,
    alerting_config=None,
    set_verbose=False,
    debug_level="INFO",
)

llm = ChatLiteLLMRouter(
    router=router,
    model_name="main",  # the alias in model_list that this chat model calls
    model_kwargs=(
        {"reasoning": {"effort": settings.REASONING_EFFORT, "summary": settings.REASONING_SUMMARY}}
        if settings.REASONING_ENABLED
        else {}
    ),
    cache=LLM_CACHE,
    # --- reply settings (None = the model's own default) ---
    temperature=None,  # not set on purpose: the gpt-5 family only accepts its default
    max_tokens=None,
    top_p=None,
    top_k=None,
    n=None,
    # --- streaming ---
    disable_streaming=False,  # do not set streaming=False: it turns token streaming off
    stream_options=None,
    # --- retries and timeouts (the router already does these) ---
    max_retries=1,
    request_timeout=None,
    # --- responses api ---
    use_responses_api=None,
    use_previous_response_id=False,
    output_version=None,
    # --- other ---
    custom_llm_provider=None,
    base_model=None,
    extra_headers=None,
    organization=None,
    metadata=None,
    tags=None,
    callbacks=None,
    rate_limiter=None,
    custom_get_token_ids=None,
    require_finish_signal=None,
    num_ctx=None,
    name=None,
    profile=None,
    verbose=False,
)
