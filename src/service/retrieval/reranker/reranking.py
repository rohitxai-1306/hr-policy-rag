"""Reranking: put the retrieved chunks in the best order with the Cohere rerank model.

Retrieval (Qdrant hybrid search) is fast but rough. The reranker reads the question and
each candidate chunk together, scores how well they match, and keeps the best few.

The model is Cohere rerank 4 Pro, served by OpenRouter (RERANK_MODEL in settings.yaml,
cohere/rerank-4-pro). The key and the base URL come from .env (OPENROUTER_API_KEY,
OPENROUTER_BASE_URL). It is a plain REST call: POST {base URL}/rerank.
"""

import logging

import requests
from langchain_core.documents import Document

from src.core.config import settings
from src.utils.exceptions import InvalidInputError, RerankError

logger = logging.getLogger(__name__)

# Seconds to wait for the rerank service to answer.
RERANK_TIMEOUT_SECONDS = 30


def rerank(
    query: str,
    candidates: list[Document],
    top_n: int = settings.TOP_K,
) -> list[Document]:
    """Return the `top_n` best candidates for the query, best first.

    Each returned Document is a copy with `relevance_score` added to its metadata.
    Raises InvalidInputError for an empty query and RerankError when the service fails
    or answers in an unexpected shape.
    """
    if not query.strip():
        logger.error("Empty query given to the reranker", extra={"event": "rerank_query_empty"})
        raise InvalidInputError("the query to rerank must not be empty")

    if not candidates:
        logger.warning("No candidates to rerank", extra={"event": "rerank_skipped"})
        return []

    top_n = min(top_n, len(candidates))
    try:
        response = requests.post(
            f"{settings.OPENROUTER_BASE_URL.rstrip('/')}/rerank",
            headers={
                "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": settings.RERANK_MODEL,
                "query": query,
                "documents": [candidate.page_content for candidate in candidates],
                "top_n": top_n,
            },
            timeout=RERANK_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
    except requests.RequestException as error:  # connection, timeout and HTTP error statuses
        logger.error(
            "Could not call the rerank service",
            extra={"event": "rerank_failed", "model": settings.RERANK_MODEL, "candidates": len(candidates)},
        )
        raise RerankError("could not call the rerank service") from error

    # Each result carries an "index" back into the candidates list and a score, best match first.
    try:
        reranked = []
        for result in response.json()["results"]:
            candidate = candidates[result["index"]]
            reranked.append(
                Document(
                    page_content=candidate.page_content,
                    metadata={**candidate.metadata, "relevance_score": result["relevance_score"]},
                )
            )
    except (ValueError, KeyError, IndexError, TypeError) as error:
        logger.error(
            "Rerank service answered in an unexpected shape",
            extra={"event": "rerank_response_invalid", "model": settings.RERANK_MODEL},
        )
        raise RerankError("rerank service answered in an unexpected shape") from error

    logger.info(
        "Reranked the candidates",
        extra={"event": "documents_reranked", "candidates": len(candidates), "returned": len(reranked), "top_n": top_n},
    )
    return reranked
