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

from src.agent.hr_assistant.cache_middleware import cache_lookup, cache_store
from src.agent.hr_assistant.guardrail_middleware import screen_answer, screen_question
from src.agent.hr_assistant.prompts import SYSTEM_PROMPT
from src.utils.exceptions import AgentError, AppError
from src.utils.tracing import configure_tracing

logger = logging.getLogger(__name__)

# Shown in LangSmith traces.
AGENT_NAME = "hr_assistant"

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
    return "The HR policy search is unavailable right now. Tell the user to try again in a moment."


def create_hr_agent(llm: BaseChatModel, tools: list, checkpointer=None, debug: bool = False):
    """Build the HR assistant agent. Raises AgentError if it cannot be built.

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
                # Safety checks (Azure Content Safety): the question before the agent runs, the answer after.
                screen_question,
                # Semantic cache: a repeated first question gets the saved answer. Saving runs after the answer check.
                cache_lookup,
                cache_store,
                screen_answer,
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
        raise AgentError("could not create the HR assistant agent") from error

    logger.info("Created the HR assistant agent", extra={"event": "agent_created", "tools": len(tools)})
    return agent
