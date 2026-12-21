"""Tools: the guarded search tool the HR assistant agent calls.

Retriever as a tool: a wide hybrid search in Qdrant, then the reranker keeps the best few
chunks. The result is plain text with the source file named, so the agent can cite it.
The agent decides when to call the tool (see agent.py).

The tool also enforces the scope in code, so the prompt is not the only thing holding it:
1. The search is limited to the HR policy categories in settings.yaml (scope.categories), so
   Finance, Sales or Operations text can never be returned, however similar it looks.
2. If even the best reranked passage scores below scope.relevance_threshold, the tool answers
   NOT_FOUND instead of handing the model a weak match to build an answer on.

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

# What the tool returns when nothing relevant was found. The system prompt tells the model what to
# do with a result that starts with NOT_FOUND.
NOT_FOUND = "NOT_FOUND: no relevant HR policy content matched this question."


def create_guarded_search_tool(vector_store: QdrantVectorStore):
    """Return a tool that searches the HR policy categories and reranks the results."""

    @tool(response_format="content_and_artifact")  # the text goes to the model, the passages are kept beside it
    def search_hr_policy(question: str, runtime: ToolRuntime) -> tuple[str, list[dict]]:
        """Search the HR policy documents for information about leave, work from home,
        probation, notice period, reimbursement, code of conduct, holidays,
        maternity and paternity leave, travel expenses, or the exit process.

        Do not use this for Finance, Sales, Operations or Business questions: it will not find anything."""
        progress = runtime.stream_writer  # sends a progress message to the screen while the tool runs
        progress("Searching the policy documents...")
        retriever = get_retriever(
            vector_store,
            k=settings.RERANK_CANDIDATE_K,
            filter_categories=settings.HR_POLICY_CATEGORIES,  # scope layer 1: only HR policy text
        )
        try:
            candidates = retriever.invoke(question)
        except Exception as error:  # connection, auth and Qdrant errors
            logger.error("Could not search the policy collection", extra={"event": "policy_search_failed"})
            raise VectorStoreError("could not search the HR policy collection") from error

        progress(f"Found {len(candidates)} passages, picking the best {settings.TOP_K}...")
        top_chunks = rerank(question, candidates, top_n=settings.TOP_K)
        best_score = top_chunks[0].metadata["relevance_score"] if top_chunks else 0.0
        logger.info(
            "Searched the HR policies",
            extra={
                "event": "policy_searched",
                "candidates": len(candidates),
                "returned": len(top_chunks),
                "best_score": round(best_score, 3),
            },
        )

        # Scope layer 2: the best passage is too weak a match, so report "not found".
        if not top_chunks or best_score < settings.RELEVANCE_THRESHOLD:
            progress("No passage was relevant enough")
            return NOT_FOUND, []

        sources = sorted({chunk.metadata.get("source", "unknown") for chunk in top_chunks})
        progress(f"Using: {', '.join(sources)}")
        passages = [
            {
                "source": chunk.metadata.get("source", "unknown"),
                "text": chunk.page_content,
                "score": chunk.metadata.get("relevance_score"),
            }
            for chunk in top_chunks
        ]
        progress({"sources": passages})
        text = "\n\n".join(f"[Source: {passage['source']}]\n{passage['text']}" for passage in passages)
        return text, passages  # the passages are saved on the tool message, so the cache can reuse them

    return search_hr_policy
