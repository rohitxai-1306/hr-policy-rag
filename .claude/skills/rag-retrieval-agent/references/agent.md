# Agent configuration (src/agent/<name>/agent.py)

`create_assistant_agent(llm, tools, checkpointer=None, debug=False)` is a thin, typed wrapper around LangChain's `create_agent`. It knows nothing about the vector store or the provider: it assembles an agent from the parts it is given (that wiring is the retrieval pipeline's job, see `retrieval-pipeline.md`). That keeps it easy to test with a fake model and a fake tool.

## create_agent parameters we set

| Parameter | Value | Why |
|---|---|---|
| `model` | the `llm` argument | `llm` from the gateway |
| `tools` | the `tools` argument | the search tool |
| `system_prompt` | `SYSTEM_PROMPT` | from `prompts.py` |
| `checkpointer` | the argument (`InMemorySaver()` or `None`) | short-term memory: same `thread_id` remembers earlier turns, a new `thread_id` starts clean |
| `name` | `AGENT_NAME` | shows in traces and when the agent is used inside a larger graph |
| `debug` | the argument | prints every step; a development aid, off by default |
| `middleware` | the list below, written inline | the safety steps around every model and tool call |

Parameters deliberately not used: `store` (long-term memory), `response_format` (structured output), `context_schema` (per-user context), `state_schema`, `interrupt_before/after`. Add one only when a real need appears. `create_agent`'s own `cache` parameter does not cache the model's replies in this setup; the reply cache is set on the model in the gateway client.

## The middleware list, in order (the first is the outermost)

0. **Safety guardrails (optional, outermost):** two plain functions from `guardrail_middleware.py`, `@before_agent(can_jump_to=["end"])` to block a question (return a refusal plus `"jump_to": "end"`, and a `RemoveMessage` so the blocked question is forgotten) and `@after_agent` to replace a blocked answer (return a message with the same id). They read the conversation from `state["messages"]`, so no separate memory helper is needed, and they guard every entry point (chat screens, CLI, Studio). Because the answer is checked after the model has written it, a streaming screen has two choices: hold the text back and show the final message once (safe), or stream it live and swap it for a warning if the check blocks it (this project: `stream_answer` sends a `replace` event, and sends the final text as one token when the model wrote nothing, e.g. a cache hit or a blocked question).
0b. **Semantic cache (optional, just inside the guardrails):** `cache_middleware.py` has `@before_agent(can_jump_to=["end"])` to embed the first question, compare it with saved ones (cosine similarity, threshold from settings) and jump to the end with the saved answer, and `@after_agent` to save a real answer. Cache only first questions (a follow-up depends on the conversation) and only answers built from search results (never refusals, errors or NOT_FOUND). Put the saver before the answer guardrail in the list, because after-agent hooks run in reverse order, so the answer is already checked when it is saved. Save the sources with the answer: have the search tool use `@tool(response_format="content_and_artifact")` and return `(text, passages)`, so the passages sit on the tool message (`artifact`); the lookup resends them with `runtime.stream_writer({"sources": ...})` so a cached answer still shows its Sources. It is an in-memory list per process; LangChain core has no semantic cache.
1. `ModelRefusalMiddleware()` - a refusal from the model is raised as `ModelRefusalError`, not shown as an answer. It is not an `AppError`, so the caller must catch it if it wants a friendly message.
2. `PIIMiddleware("email", strategy="redact")` and `PIIMiddleware("credit_card", strategy="redact")` - those values in the user's message are replaced with `[REDACTED_...]` before the model sees them.
3. `ModelRetryMiddleware(max_retries, initial_delay, max_delay)` - retries a failed model call with growing waits.
4. `ModelCallLimitMiddleware(run_limit, exit_behavior="end")` - at most N model calls per question; then the run ends with a short message. Stops loops and runaway cost. No per-conversation limit, so long chats are not cut off.
5. `ToolErrorMiddleware(handle_tool_error)` - when the tool still fails after its retries, the model gets a plain sentence and can tell the user. The handler converts only the app's own errors (`AppError`); any other error (a bug) returns `None` and is raised, never hidden.
6. `ToolRetryMiddleware(..., on_failure="error")` - retries a failed tool call, then re-raises so step 5 can convert it. This order (error handler outside, retry inside) is what makes the handler see the final failure.
7. `ToolCallLimitMiddleware(run_limit, exit_behavior="continue")` - at most N tool calls per question; then the model is told and answers with what it already has.

Why the list is written inline in `create_agent(...)` and not built by a helper: each item has a one-line comment next to it, so the whole safety policy reads top to bottom in one place.

Constants at the top of the module: `AGENT_NAME`, `MAX_RETRIES`, `RETRY_INITIAL_DELAY_SECONDS`, `RETRY_MAX_DELAY_SECONDS`, `MAX_MODEL_CALLS_PER_QUESTION`, `MAX_SEARCHES_PER_QUESTION`.

**Tracing:** `create_assistant_agent` calls `configure_tracing()` first (template in the app-logging-and-exceptions skill), so any caller that builds the agent is traced when settings ask for it. Tracing uploads questions, retrieved text and answers.

**Log field names:** never use `name`, `message` or other log-record attribute names as `extra` keys; use `agent_name`, `tool`, and so on.

```python
"""Agent: the chat model, the search tool, the system prompt, short-term memory and
safety middleware, tied together by LangChain's create_agent.
"""

import logging

from langchain.agents import create_agent
from langchain.agents.middleware import (
    ModelCallLimitMiddleware,
    ModelRefusalMiddleware,
    ModelRetryMiddleware,
    PIIMiddleware,
    ToolCallLimitMiddleware,
    ToolErrorMiddleware,
    ToolRetryMiddleware,
)
from langchain_core.language_models import BaseChatModel

from src.agent.assistant.prompts import SYSTEM_PROMPT
from src.utils.exceptions import AgentError, AppError
from src.utils.tracing import configure_tracing

logger = logging.getLogger(__name__)

# Shown in LangSmith traces.
AGENT_NAME = "assistant"

# A failed model or tool call is tried again twice, waiting 2 s, then 4 s (never more than 20 s).
MAX_RETRIES = 2
RETRY_INITIAL_DELAY_SECONDS = 2.0
RETRY_MAX_DELAY_SECONDS = 20.0

# Limits for ONE question, so a confused model cannot loop and run up cost.
MAX_MODEL_CALLS_PER_QUESTION = 6
MAX_SEARCHES_PER_QUESTION = 3


def handle_tool_error(error: Exception, request) -> str | None:
    """When the search fails for good, give the model a plain message instead of the technical error.

    Only the app's own errors are handled. Any other error (a bug) returns None and is raised.
    """
    if not isinstance(error, AppError):
        return None
    logger.error("Tool failed after retries", extra={"event": "tool_failed", "tool": request.tool_call["name"]})
    return "The search is unavailable right now. Tell the user to try again in a moment."


def create_assistant_agent(llm: BaseChatModel, tools: list, checkpointer=None, debug: bool = False):
    """Build the assistant agent. Raises AgentError if it cannot be built.

    checkpointer (for example InMemorySaver) gives the agent memory: calls with the same
    thread_id remember each other, a new thread_id starts clean.
    debug=True prints every step to the terminal.
    LangSmith tracing is switched on here (when settings ask for it), before the first model call.
    """
    configure_tracing()
    try:
        agent = create_agent(
            model=llm,
            tools=tools,
            system_prompt=SYSTEM_PROMPT,
            checkpointer=checkpointer,
            name=AGENT_NAME,
            debug=debug,
            # The first one is the outermost.
            middleware=[
                # A refusal from the model is raised as an error, not shown as an answer.
                ModelRefusalMiddleware(),
                # Emails and card numbers typed by the user are hidden from the model.
                PIIMiddleware("email", strategy="redact"),
                PIIMiddleware("credit_card", strategy="redact"),
                # A failed model call is tried again.
                ModelRetryMiddleware(
                    max_retries=MAX_RETRIES,
                    initial_delay=RETRY_INITIAL_DELAY_SECONDS,
                    max_delay=RETRY_MAX_DELAY_SECONDS,
                ),
                # At most 6 model calls per question, then the run ends with a short message.
                ModelCallLimitMiddleware(run_limit=MAX_MODEL_CALLS_PER_QUESTION, exit_behavior="end"),
                # If the search still fails after its retries, the model gets a plain message.
                ToolErrorMiddleware(handle_tool_error),
                # A failed search is tried again, then handed to the error step above.
                ToolRetryMiddleware(
                    max_retries=MAX_RETRIES,
                    initial_delay=RETRY_INITIAL_DELAY_SECONDS,
                    max_delay=RETRY_MAX_DELAY_SECONDS,
                    on_failure="error",
                ),
                # At most 3 searches per question, then the model answers with what it has.
                ToolCallLimitMiddleware(run_limit=MAX_SEARCHES_PER_QUESTION, exit_behavior="continue"),
            ],
        )
    except Exception as error:  # an invalid model, tool or checkpointer makes the library raise
        logger.error("Could not create the agent", extra={"event": "agent_create_failed", "tools": len(tools)})
        raise AgentError("could not create the assistant agent") from error

    logger.info("Created the assistant agent", extra={"event": "agent_created", "tools": len(tools)})
    return agent
```

