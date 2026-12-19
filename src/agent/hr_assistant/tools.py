"""Tools: the search tool the HR assistant agent calls.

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
    """Return a tool that searches the HR policy collection and reranks the results."""

    @tool
    def search_hr_policy(question: str) -> str:
        """Search the HR policy documents for information about leave, work from home,
        probation, notice period, reimbursement, code of conduct, holidays,
        maternity and paternity leave, travel expenses, or the exit process."""
        retriever = get_retriever(vector_store, k=settings.RERANK_CANDIDATE_K)
        try:
            candidates = retriever.invoke(question)
        except Exception as error:  # connection, auth and Qdrant errors
            logger.error("Could not search the policy collection", extra={"event": "policy_search_failed"})
            raise VectorStoreError("could not search the HR policy collection") from error

        top_chunks = rerank(question, candidates, top_n=settings.TOP_K)
        logger.info(
            "Searched the HR policies",
            extra={"event": "policy_searched", "candidates": len(candidates), "returned": len(top_chunks)},
        )
        if not top_chunks:
            return "No matching HR policy text was found."

        return "\n\n".join(
            f"[Source: {chunk.metadata.get('source', 'unknown')}]\n{chunk.page_content}" for chunk in top_chunks
        )

    return search_hr_policy
