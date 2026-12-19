# Reranker (src/service/retrieval/reranker/reranking.py)

Retrieval is fast but rough: it ranks by vector and keyword similarity, one chunk at a time. A rerank model reads the question and each candidate **together** and re-scores the shortlist, which is where most of the answer-quality gain comes from. The pattern is two-stage: retrieve **wide** (`RERANK_CANDIDATE_K`, for example 12), rerank **narrow** (`TOP_K`, for example 5).

Why a plain function over `requests`:
- Rerank providers expose a small REST call (`POST {base URL}/rerank` with `model`, `query`, `documents`, `top_n`; the answer is `results[{index, relevance_score}]`). A function that does exactly that is the whole feature.
- A vendor SDK or a LangChain rerank wrapper assumes the vendor's own URL layout, so it often does not fit a provider that serves the same model at a different path. Check the provider's path before choosing a wrapper.
- Results come back as **copies** of the Documents with `relevance_score` added to the metadata; the candidates passed in are never changed.

Failure handling (all raised as the app's own errors, logged once first):
- empty query: `InvalidInputError` (raised before any call);
- no candidates: warning, returns `[]`;
- connection, timeout or HTTP error (including 429 rate limit): `RerankError`;
- an answer that is not the expected shape (bad JSON, no `results`, an index out of range): `RerankError`.

Never log the query or chunk text, only counts.

**Rate limits are a deployment setting, not a code problem.** Some deployments allow very few requests per minute; retries inside the same minute cannot succeed and only waste quota. Read the provider's rate-limit response headers (for example `x-ratelimit-limit-requests`) before tuning retry delays, and raise the quota at the provider. A fallback that returns the retrieval order when reranking fails is a reasonable addition; it is not in this pattern by default so a failure is visible.

```python
"""Reranking: put the retrieved chunks in the best order with a rerank model.

Retrieval (Qdrant hybrid search) is fast but rough. The reranker reads the question and
each candidate chunk together, scores how well they match, and keeps the best few.

The model is a rerank model served by a provider over REST (RERANK_MODEL in settings.yaml,
for example vendor/rerank-model). The key and the base URL come from .env (RERANK_API_KEY,
RERANK_BASE_URL). It is a plain REST call: POST {base URL}/rerank.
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
            f"{settings.RERANK_BASE_URL.rstrip('/')}/rerank",
            headers={
                "Authorization": f"Bearer {settings.RERANK_API_KEY}",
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
```

Settings used: `RERANK_API_KEY`, `RERANK_BASE_URL` (.env); `RERANK_MODEL`, `TOP_K` (settings.yaml). `requests` goes in both dependency files.
