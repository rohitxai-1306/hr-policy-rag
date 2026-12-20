"""Tools: the search tool the HR assistant agent calls.

Retriever as a tool: a wide hybrid search in Qdrant, then the reranker keeps the best
few chunks. The result is plain text with the source file named, so the agent can cite it.
The agent decides when to call the tool (see agent.py).

While it works, the tool sends short progress messages ("Found 12 passages...") through
runtime.stream_writer, and at the end the passages it used, so the chat screens can show the
sources. The streaming chat screens show them live; a normal ask() ignores them.
"""

import logging

from langchain.tools import ToolRuntime, tool
from langchain_qdrant import QdrantVectorStore

from src.core.config import settings
from src.service.retrieval.vector_store.qdrant_service import get_retriever
from src.service.retrieval.reranker.reranking import rerank
from src.utils.exceptions import VectorStoreError

logger = logging.getLogger(__name__)


def create_search_tool(vector_store: QdrantVectorStore):
    """Return a tool that searches the HR policy collection and reranks the results."""

    @tool
    def search_hr_policy(question: str, runtime: ToolRuntime) -> str:
        """Search the HR policy documents for information about leave, work from home,
        probation, notice period, reimbursement, code of conduct, holidays,
        maternity and paternity leave, travel expenses, or the exit process."""
        progress = runtime.stream_writer  # sends a progress message to the screen while the tool runs
        progress("Searching the policy documents...")
        retriever = get_retriever(vector_store, k=settings.RERANK_CANDIDATE_K)
        try:
            candidates = retriever.invoke(question)
        except Exception as error:  # connection, auth and Qdrant errors
            logger.error("Could not search the policy collection", extra={"event": "policy_search_failed"})
            raise VectorStoreError("could not search the HR policy collection") from error

        progress(f"Found {len(candidates)} passages, picking the best {settings.TOP_K}...")
        top_chunks = rerank(question, candidates, top_n=settings.TOP_K)
        logger.info(
            "Searched the HR policies",
            extra={"event": "policy_searched", "candidates": len(candidates), "returned": len(top_chunks)},
        )
        if not top_chunks:
            return "No matching HR policy text was found."

        sources = sorted({chunk.metadata.get("source", "unknown") for chunk in top_chunks})
        progress(f"Using: {', '.join(sources)}")
        progress(
            {
                "sources": [
                    {
                        "source": chunk.metadata.get("source", "unknown"),
                        "text": chunk.page_content,
                        "score": chunk.metadata.get("relevance_score"),
                    }
                    for chunk in top_chunks
                ]
            }
        )
        return "\n\n".join(
            f"[Source: {chunk.metadata.get('source', 'unknown')}]\n{chunk.page_content}" for chunk in top_chunks
        )

    return search_hr_policy
