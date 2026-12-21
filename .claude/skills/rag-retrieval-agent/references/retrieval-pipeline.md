# Retrieval pipeline (src/service/retrieval/retrieval_pipeline.py)

The glue between the stored documents and the agent. Two plain functions, no hidden state:

- `build_agent(use_memory=True, debug=False)` - connect to the collection, build the tool, set up memory, build the agent. Written as numbered steps so the order reads at a glance. Raises `VectorStoreError` if the collection is missing or empty (run ingestion once).
- `ask(agent, question, thread_id="default-session")` - send one question and return the answer text.

Why it is shaped like this:
- **The agent is built once and passed in.** The caller (chat, demo, a web app) builds it at start-up, so a missing collection stops the program immediately with a clear message, and every question reuses the same agent and memory.
- **`ask` does not build anything,** so it is trivial to test with a fake agent.
- **`thread_id` is the conversation.** One id per chat window or user session; `/new` in the chat just makes a new id.
- **The `invoke` payload is written one item per line** (`messages` -> one message -> `role`, `content`; `config` -> `configurable` -> `thread_id`) because the nesting is the part people get wrong.
- **`.text` of the last message** is the plain answer string even when the model returns content as a list of blocks.
- **Errors:** an empty question raises `InvalidInputError` before any work; anything the agent, its middleware or the model raises is logged once and raised as `AgentError` from the original.
- Do not ingest here, and do not read settings other than the collection name; everything else is inside the parts.

```python
"""Retrieval pipeline: build the assistant agent, then ask it questions.

    question -> agent (search tool + memory) -> answer

Ingestion is separate. This only reads the Qdrant collection that ingestion already built.
"""

import logging

from langgraph.checkpoint.memory import InMemorySaver

from src.agent.assistant.agent import create_assistant_agent
from src.agent.assistant.tools import create_guarded_search_tool
from src.core.config import settings
from src.gateway.client import llm
from src.service.retrieval.vector_store.qdrant_service import load_vector_store
from src.utils.exceptions import AgentError, InvalidInputError

logger = logging.getLogger(__name__)


def build_agent(use_memory: bool = True, debug: bool = False):
    """Connect to the document collection and build the agent (model + search tool + memory).

    use_memory=True lets the agent remember earlier turns of the same thread_id.
    debug=True prints every step of the agent to the terminal.
    Raises VectorStoreError if the collection is missing or empty (run ingestion once).
    """
    vector_store = load_vector_store(settings.QDRANT_COLLECTION_NAME)  # 1 connect to the documents
    tools = [create_guarded_search_tool(vector_store)]  # 2 the search tool
    checkpointer = InMemorySaver() if use_memory else None  # 3 the memory

    return create_assistant_agent(  # 4 model + tools + memory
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
```

Dependencies: `langgraph` is imported directly (`InMemorySaver`), so it goes in both `requirements.txt` and `pyproject.toml` with `langchain` and `langchain-core`.
