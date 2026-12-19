# Agent tools (src/agent/<name>/tools.py)

The search tool is a **retriever as a tool**: wide search, rerank, narrow cited result. The agent decides when to call it.

Why it is built this way:
- **A factory (`create_search_tool(vector_store)`)** closes over the connected vector store, so the tool needs no globals and tests can pass a fake store.
- **The docstring is part of the tool.** The model reads it to decide whether to call the tool, so it names the subjects the documents cover in the user's words. Keep it in step with the system prompt's topic list.
- **The tool returns one plain string** of `[Source: <file>]` + chunk text blocks separated by blank lines, so the model can cite. An empty result returns a short sentence ("No matching text was found.") instead of an empty string, so the model knows nothing matched.
- **Errors:** a failed search is logged once and raised as `VectorStoreError`; a failed rerank raises `RerankError` from `rerank()`. The agent's tool-error middleware turns those into a plain message for the model, so the technical detail never reaches the user.
- Log counts only (`candidates`, `returned`), never the question or chunk text.

```python
"""Tools: the search tool the assistant agent calls.

Retriever as a tool: a wide hybrid search in Qdrant, then the reranker keeps the best
few chunks. The result is plain text with the source file named, so the agent can cite it.
The agent decides when to call the tool (see agent.py).
"""

import logging

from langchain.tools import tool
from langchain_qdrant import QdrantVectorStore

from src.core.config import settings
from src.service.retrieval.vector_store.qdrant_service import get_retriever
from src.service.retrieval.reranker.reranking import rerank
from src.utils.exceptions import VectorStoreError

logger = logging.getLogger(__name__)


def create_search_tool(vector_store: QdrantVectorStore):
    """Return a tool that searches the document collection and reranks the results."""

    @tool
    def search_documents(question: str) -> str:
        """Search the documents for information about <list the subjects the documents cover,
        in the words a user would use>."""
        retriever = get_retriever(vector_store, k=settings.RERANK_CANDIDATE_K)
        try:
            candidates = retriever.invoke(question)
        except Exception as error:  # connection, auth and Qdrant errors
            logger.error("Could not search the collection", extra={"event": "search_failed"})
            raise VectorStoreError("could not search the collection") from error

        top_chunks = rerank(question, candidates, top_n=settings.TOP_K)
        logger.info(
            "Searched the documents",
            extra={"event": "documents_searched", "candidates": len(candidates), "returned": len(top_chunks)},
        )
        if not top_chunks:
            return "No matching text was found."

        return "\n\n".join(
            f"[Source: {chunk.metadata.get('source', 'unknown')}]\n{chunk.page_content}" for chunk in top_chunks
        )

    return search_documents
```

Settings used: `RERANK_CANDIDATE_K`, `TOP_K` (settings.yaml).
