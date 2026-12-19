"""Reranking: put the retrieved chunks in the best order with the Cohere rerank model.

Retrieval (Qdrant hybrid search) is fast but rough. The reranker reads the question and
each candidate chunk together, scores how well they match, and keeps the best few.

The model is the Foundry deployment named in settings.yaml (RERANK_DEPLOYMENT,
Cohere-rerank-v4.0-fast), used through LangChain's CohereRerank. The endpoint and
key come from .env (AZURE_RERANK_ENDPOINT, AZURE_RERANK_API_KEY).
"""

import logging

import cohere
from langchain_cohere import CohereRerank
from langchain_core.documents import Document

from src.core.config import settings
from src.utils.exceptions import InvalidInputError, RerankError

logger = logging.getLogger(__name__)

# Seconds to wait for the rerank service to answer.
RERANK_TIMEOUT_SECONDS = 30

# The endpoint in .env is the full rerank URL. The Cohere client adds this path itself,
# so it is cut off before the URL is handed over.
RERANK_PATH = "/v2/rerank"


def get_reranker(top_n: int) -> CohereRerank:
    """Connect to the Cohere rerank deployment on Azure. It keeps the best `top_n` documents."""
    client = cohere.ClientV2(
        settings.AZURE_RERANK_API_KEY,
        base_url=settings.AZURE_RERANK_ENDPOINT.removesuffix(RERANK_PATH),
        timeout=RERANK_TIMEOUT_SECONDS,
    )
    return CohereRerank(client=client, model=settings.RERANK_DEPLOYMENT, top_n=top_n)


def rerank(
    query: str,
    candidates: list[Document],
    top_n: int = settings.TOP_K,
) -> list[Document]:
    """Return the `top_n` best candidates for the query, best first.

    Each returned Document is a copy with `relevance_score` added to its metadata.
    Raises InvalidInputError for an empty query and RerankError when the service fails.
    """
    if not query.strip():
        logger.error("Empty query given to the reranker", extra={"event": "rerank_query_empty"})
        raise InvalidInputError("the query to rerank must not be empty")

    if not candidates:
        logger.warning("No candidates to rerank", extra={"event": "rerank_skipped"})
        return []

    top_n = min(top_n, len(candidates))
    try:
        reranked = get_reranker(top_n).compress_documents(candidates, query)
    except Exception as error:  # the Cohere client raises its own error types (API, timeout, connection)
        logger.error(
            "Could not call the rerank service",
            extra={"event": "rerank_failed", "deployment": settings.RERANK_DEPLOYMENT, "candidates": len(candidates)},
        )
        raise RerankError("could not call the rerank service") from error

    logger.info(
        "Reranked the candidates",
        extra={"event": "documents_reranked", "candidates": len(candidates), "returned": len(reranked), "top_n": top_n},
    )
    return list(reranked)
