# Embedding (src/ingestion/embedding/embedding.py)

Creates the embedding model and embeds text. Deployment name, API version and dimensions come from settings.yaml; endpoint and key from .env.

## embedding.py

```python
"""Embedding: turn text into vectors with the Azure OpenAI embedding model.

The model is the deployment named in settings.yaml (text-embedding-3-small) with
1536 dimensions. The endpoint and API key come from .env. The vectors are stored in
Qdrant, so the dimension here must match the Qdrant collection.
"""

import logging

from langchain_openai import AzureOpenAIEmbeddings

from src.core.config import settings
from src.utils.exceptions import EmbeddingError

logger = logging.getLogger(__name__)


def get_embeddings_model() -> AzureOpenAIEmbeddings:
    """Return the Azure OpenAI embeddings model. Raises EmbeddingError if it cannot be created."""
    try:
        embeddings_model = AzureOpenAIEmbeddings(
            azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
            api_key=settings.AZURE_OPENAI_API_KEY,
            api_version=settings.AZURE_OPENAI_API_VERSION,
            azure_deployment=settings.AZURE_OPENAI_EMBEDDING_DEPLOYMENT,
            dimensions=settings.EMBEDDING_DIMENSIONS,
        )
    except Exception as error:  # the client library raises several kinds of errors on bad settings
        logger.error(
            "Could not create the embeddings model",
            extra={"event": "embeddings_model_failed", "deployment": settings.AZURE_OPENAI_EMBEDDING_DEPLOYMENT},
        )
        raise EmbeddingError("could not create the embeddings model") from error

    logger.info(
        "Created the embeddings model",
        extra={
            "event": "embeddings_model_ready",
            "deployment": settings.AZURE_OPENAI_EMBEDDING_DEPLOYMENT,
            "dimensions": settings.EMBEDDING_DIMENSIONS,
        },
    )
    return embeddings_model


def embed_texts(embeddings_model: AzureOpenAIEmbeddings, texts: list[str]) -> list[list[float]]:
    """Embed a list of texts and return one vector per text, in the same order.

    Raises EmbeddingError when the call fails or a vector has the wrong number of dimensions.
    """
    if not texts:
        logger.warning("No texts to embed", extra={"event": "embedding_skipped"})
        return []

    try:
        vectors = embeddings_model.embed_documents(texts)
    except Exception as error:  # network, rate limit and auth errors all end up here
        logger.error("Could not embed texts", extra={"event": "embedding_failed", "texts": len(texts)})
        raise EmbeddingError("could not embed texts") from error

    if any(len(vector) != settings.EMBEDDING_DIMENSIONS for vector in vectors):
        logger.error(
            "Vector size does not match the setting",
            extra={"event": "embedding_dimension_mismatch", "expected": settings.EMBEDDING_DIMENSIONS},
        )
        raise EmbeddingError(f"embedding vectors must have {settings.EMBEDDING_DIMENSIONS} dimensions")

    logger.info("Embedded texts", extra={"event": "texts_embedded", "texts": len(texts)})
    return vectors
```

## Swap points and rules

- **Two functions:** `get_embeddings_model()` (build the client, log `embeddings_model_ready` with `deployment`, `dimensions`) and `embed_texts(model, texts)` (embed, check, log `texts_embedded`).
- **Dimension check:** every vector must have `settings.EMBEDDING_DIMENSIONS` entries, else log `embedding_dimension_mismatch` and raise `EmbeddingError`. The Qdrant collection dimension must match.
- Empty `texts` -> `warning` (`embedding_skipped`), return `[]`.
- Failures -> `EmbeddingError(...) from error`; log `embeddings_model_failed` / `embedding_failed`.
- **Swap points:** another provider keeps both function names and the dimension check; only the constructor changes.
