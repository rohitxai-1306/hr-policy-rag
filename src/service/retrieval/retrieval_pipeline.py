"""Retrieval pipeline: build the HR assistant agent, then ask it questions.

    question -> agent (search tool + memory) -> answer

Ingestion is separate. This only reads the Qdrant collection that ingestion already built.
"""

import logging

from langgraph.checkpoint.memory import InMemorySaver

from src.agent.hr_assistant.agent import create_hr_agent
from src.agent.hr_assistant.tools import create_guarded_search_tool
from src.core.config import settings
from src.gateway.client import llm
from src.service.retrieval.vector_store.qdrant_service import load_vector_store
from src.utils.exceptions import AgentError, InvalidInputError

logger = logging.getLogger(__name__)


def build_agent(use_memory: bool = True, debug: bool = False):
    """Connect to the HR policy collection and build the agent (model + search tool + memory).

    use_memory=True lets the agent remember earlier turns of the same thread_id.
    debug=True prints every step of the agent to the terminal.
    Raises VectorStoreError if the collection is missing or empty (run ingestion once).
    """
    vector_store = load_vector_store(settings.QDRANT_COLLECTION_NAME)  # 1 connect to the policies
    tools = [create_guarded_search_tool(vector_store)]  # 2 the search tool
    checkpointer = InMemorySaver() if use_memory else None  # 3 the memory

    return create_hr_agent(  # 4 model + tools + memory
        llm=llm,
        tools=tools,
        checkpointer=checkpointer,
        debug=debug,
    )


def ask(agent, question: str, thread_id: str = "default-session") -> str:
    """Ask one question and return the answer text.

    The same thread_id remembers earlier turns; a new thread_id starts a new conversation.
    """
    if not question.strip():
        raise InvalidInputError("the question must not be empty")

    try:
        response = agent.invoke(
            {
                "messages": [
                    {
                        "role": "user",
                        "content": question,
                    }
                ]
            },
            config={
                "configurable": {
                    "thread_id": thread_id,
                }
            },
        )
        return response["messages"][-1].text
    except Exception as error:  # the agent, its middleware and the model raise many kinds of errors
        logger.error("The agent could not answer", extra={"event": "ask_failed", "thread_id": thread_id})
        raise AgentError("the agent could not answer the question") from error
