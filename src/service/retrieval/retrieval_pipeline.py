"""Retrieval pipeline: wire the components into one agent, and the ask() flow that drives it.

    question -> agent (search tool + short-term memory) -> answer
                         |
                         +-> search tool: Qdrant hybrid search -> rerank -> cited chunks

Ingestion is separate (ingestion/ingestion_pipeline.py). build_hr_assistant() only connects to
the Qdrant collection that ingestion already built; it never ingests.
"""

import logging

from langgraph.checkpoint.memory import InMemorySaver

from src.agent.hr_assistant.agent import create_hr_agent
from src.agent.hr_assistant.tools import create_search_tool
from src.core.config import settings
from src.gateway.client import get_llm
from src.service.retrieval.vector_store.qdrant_service import load_vector_store
from src.utils.exceptions import AgentError, InvalidInputError

logger = logging.getLogger(__name__)


def build_hr_assistant(use_memory: bool = True, debug: bool = False):
    """Connect to the HR policy collection and build the agent (model + search tool + memory).

    Returns the agent; drive it with ask(). With use_memory the agent remembers earlier turns
    of the same thread_id. Raises VectorStoreError if the collection is missing or empty (run
    ingestion once to fill it), and AgentError if the agent cannot be built.
    """
    vector_store = load_vector_store(settings.QDRANT_COLLECTION_NAME)
    checkpointer = InMemorySaver() if use_memory else None
    return create_hr_agent(
        get_llm(),
        [create_search_tool(vector_store)],
        checkpointer=checkpointer,
        debug=debug,
    )


def ask(agent, question: str, thread_id: str = "default-session") -> str:
    """Run one turn through the agent and return the answer text.

    The same thread_id across calls means the agent remembers earlier turns. Use a different
    thread_id to start a new conversation (for example one per chat window).
    Raises InvalidInputError for an empty question and AgentError if the agent fails.
    """
    if not question.strip():
        logger.error("Empty question given to the agent", extra={"event": "question_empty"})
        raise InvalidInputError("the question must not be empty")

    try:
        response = agent.invoke(
            {"messages": [{"role": "user", "content": question}]},
            config={"configurable": {"thread_id": thread_id}},
        )
        # .text is the plain answer string, even when the model returns content as a list of blocks.
        answer = response["messages"][-1].text
    except Exception as error:  # the agent, its middleware and the model raise many kinds of errors
        logger.error("The agent could not answer", extra={"event": "ask_failed", "thread_id": thread_id})
        raise AgentError("the agent could not answer the question") from error

    logger.info("Answered a question", extra={"event": "question_answered", "thread_id": thread_id})
    return answer
