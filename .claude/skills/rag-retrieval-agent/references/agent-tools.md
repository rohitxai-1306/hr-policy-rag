# Agent tools (src/agent/<name>/tools.py)

The search tool is a **retriever as a tool**: wide search, rerank, narrow cited result. The agent decides when to call it.

Why it is built this way:
- **A factory (`create_guarded_search_tool(vector_store)`)** closes over the connected vector store, so the tool needs no globals and tests can pass a fake store.
- **The docstring is part of the tool.** The model reads it to decide whether to call the tool, so it names the subjects the documents cover in the user's words. Keep it in step with the system prompt's topic list.
- **The tool returns one plain string** of `[Source: <file>]` + chunk text blocks separated by blank lines, so the model can cite. When nothing relevant is found the tool returns a `NOT_FOUND: ...` sentence instead of an empty string, and the system prompt says what to do with it.
- **Scope is enforced in code, in two layers:** (1) the search is limited to the allowed categories from settings (`filter_categories`, needs a payload index), so text from other domains can never be returned; (2) if the best reranked score is below `scope.relevance_threshold`, the tool returns `NOT_FOUND` instead of a weak match. The threshold is a coarse backstop, not a classifier: calibrate it on real questions (in-scope questions here score 0.8-0.95, unrelated chatter below 0.3, but a finance question can score 0.5), and let the prompt's "answer only from the results" rule handle the middle.
- **Errors:** a failed search is logged once and raised as `VectorStoreError`; a failed rerank raises `RerankError` from `rerank()`. The agent's tool-error middleware turns those into a plain message for the model, so the technical detail never reaches the user.
- Log counts only (`candidates`, `returned`), never the question or chunk text.

```python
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

    @tool
    def search_hr_policy(question: str, runtime: ToolRuntime) -> str:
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
            return NOT_FOUND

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
```

Settings used: `RERANK_CANDIDATE_K`, `TOP_K` (settings.yaml).
