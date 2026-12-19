# Vector store service (src/service/retrieval/vector_store/<store>_service.py)

Lives under `src/service/retrieval/vector_store/`, not in ingestion: ingestion calls `build_vector_store`, the query pipeline calls `load_vector_store` and `get_retriever`. Canonical code (Qdrant, hybrid search):

## qdrant_service.py

```python
"""Qdrant service: store chunk embeddings in Qdrant Cloud and search them.

Covers retrieval, metadata filtering and hybrid (dense + sparse) search.

    DENSE  - vector search, matches meaning
    SPARSE - keyword search (BM25), matches exact words

Two entry points:
  build_vector_store(chunks)  - embed the chunks and upsert them. Only ingestion calls this.
  load_vector_store()         - connect to an EXISTING collection, no embedding.
                                The query pipeline uses this.

A LangChain Document is stored with its text and metadata in the Qdrant payload
and its embedding in the vector field.
"""

import logging
import uuid
from functools import lru_cache

from langchain_core.documents import Document
from langchain_qdrant import FastEmbedSparse, QdrantVectorStore, RetrievalMode
from qdrant_client import QdrantClient
from qdrant_client.models import FieldCondition, Filter, MatchAny, PayloadSchemaType

from src.core.config import settings
from src.ingestion.embedding.embedding import get_embeddings_model
from src.utils.exceptions import VectorStoreError

logger = logging.getLogger(__name__)

# Fixed, arbitrary namespace so the same chunk always gets the same point ID.
POINT_ID_NAMESPACE = uuid.UUID("5b9c1a1e-8b1a-4f7d-9d5e-2b6a7c9d1e3f")

# The keyword (sparse) model used for hybrid search.
SPARSE_MODEL_NAME = "Qdrant/bm25"

# The metadata field we filter on. It needs a payload index in Qdrant.
CATEGORY_FIELD = "metadata.doc_category"


@lru_cache(maxsize=1)
def get_qdrant_client() -> QdrantClient:
    """One client for the whole process. It holds a connection pool, so it is reused."""
    return QdrantClient(url=settings.QDRANT_URL, api_key=settings.QDRANT_API_KEY)


def collection_exists(collection_name: str) -> bool:
    """True only if the collection exists AND has at least one point in it."""
    try:
        client = get_qdrant_client()
        if not client.collection_exists(collection_name):
            return False
        return client.count(collection_name).count > 0
    except Exception as error:  # connection, auth and server errors from Qdrant
        logger.error(
            "Could not check the Qdrant collection",
            extra={"event": "collection_check_failed", "collection": collection_name},
        )
        raise VectorStoreError(f"could not check Qdrant collection: {collection_name}") from error


def load_vector_store(
    collection_name: str = settings.QDRANT_COLLECTION_NAME,
) -> QdrantVectorStore:
    """Connect to an existing Qdrant collection for hybrid (dense + keyword) search. No embedding, no upsert.

    Raises VectorStoreError if the collection is missing or empty. The fix is to run ingestion once.
    """
    if not collection_exists(collection_name):
        logger.error(
            "Qdrant collection is missing or empty",
            extra={"event": "collection_missing", "collection": collection_name},
        )
        raise VectorStoreError(
            f"Qdrant collection '{collection_name}' is missing or empty. Run ingestion once to fill it."
        )

    try:
        vector_store = QdrantVectorStore.from_existing_collection(
            collection_name=collection_name,
            embedding=get_embeddings_model(),  # dense vectors: meaning
            sparse_embedding=FastEmbedSparse(model_name=SPARSE_MODEL_NAME),  # sparse vectors: keywords (BM25)
            retrieval_mode=RetrievalMode.HYBRID,  # use both
            url=settings.QDRANT_URL,
            api_key=settings.QDRANT_API_KEY,
        )
    except Exception as error:
        logger.error(
            "Could not open the Qdrant collection",
            extra={"event": "vector_store_load_failed", "collection": collection_name},
        )
        raise VectorStoreError(f"could not open Qdrant collection: {collection_name}") from error

    logger.info(
        "Loaded the vector store",
        extra={"event": "vector_store_loaded", "collection": collection_name},
    )
    return vector_store


def stable_chunk_id(chunk: Document) -> str:
    """A point ID made from the source and the chunk text, so the same chunk always gets the same ID.

    Without this, every run would insert a fresh copy of each chunk. With stable IDs,
    running ingestion again overwrites the old points instead (a true upsert).
    """
    key = f"{chunk.metadata.get('source', '')}::{chunk.page_content}"
    return str(uuid.uuid5(POINT_ID_NAMESPACE, key))


def build_vector_store(
    chunks: list[Document],
    collection_name: str = settings.QDRANT_COLLECTION_NAME,
) -> QdrantVectorStore:
    """Embed every chunk and upsert it into a Qdrant Cloud collection.

    Both dense (meaning) and sparse (keyword) vectors are stored, so the collection
    can be opened in hybrid mode by load_vector_store().
    """
    if not chunks:
        logger.error("No chunks to store", extra={"event": "build_skipped", "collection": collection_name})
        raise VectorStoreError("no chunks to store in the vector store")

    try:
        vector_store = QdrantVectorStore.from_documents(
            documents=chunks,
            embedding=get_embeddings_model(),
            sparse_embedding=FastEmbedSparse(model_name=SPARSE_MODEL_NAME),
            retrieval_mode=RetrievalMode.HYBRID,
            ids=[stable_chunk_id(chunk) for chunk in chunks],
            url=settings.QDRANT_URL,
            api_key=settings.QDRANT_API_KEY,
            collection_name=collection_name,
        )

        # Filtering on a metadata field needs a payload index, or Qdrant answers
        # "Index required but not found". Creating it again is harmless.
        vector_store.client.create_payload_index(
            collection_name=collection_name,
            field_name=CATEGORY_FIELD,
            field_schema=PayloadSchemaType.KEYWORD,
        )
    except Exception as error:  # embedding, connection and Qdrant errors
        logger.error(
            "Could not build the vector store",
            extra={"event": "vector_store_build_failed", "collection": collection_name, "chunks": len(chunks)},
        )
        raise VectorStoreError(f"could not build Qdrant collection: {collection_name}") from error

    logger.info(
        "Built the vector store",
        extra={"event": "vector_store_built", "collection": collection_name, "chunks": len(chunks)},
    )
    return vector_store


def get_retriever(
    vector_store: QdrantVectorStore,
    k: int = settings.TOP_K,
    filter_categories: set[str] | list[str] | None = None,
):
    """Turn a vector store into a retriever that returns the top k chunks.

    filter_categories limits results to an allow-list of categories.
    Pass one category for a single topic, or the full list as a scope guardrail.
    """
    search_kwargs = {"k": k}

    if filter_categories:
        search_kwargs["filter"] = Filter(
            must=[FieldCondition(key=CATEGORY_FIELD, match=MatchAny(any=list(filter_categories)))]
        )

    logger.info(
        "Created a retriever",
        extra={"event": "retriever_created", "k": k, "categories": len(filter_categories or [])},
    )
    return vector_store.as_retriever(search_kwargs=search_kwargs)
```

## Swap points and rules

- **Public API:** `get_qdrant_client()` (`@lru_cache(maxsize=1)`), `collection_exists()`, `stable_chunk_id()`, `build_vector_store(chunks, collection_name=...)`, `load_vector_store(collection_name=...)`, `get_retriever(vector_store, k=settings.TOP_K, filter_categories=None)`.
- **Always hybrid:** dense `embedding=get_embeddings_model()` + `sparse_embedding=FastEmbedSparse(model_name=SPARSE_MODEL_NAME)` + `retrieval_mode=RetrievalMode.HYBRID`, written out inline in both `from_documents` and `from_existing_collection` (no options helper). Build and load must agree, or a dense-only collection cannot be opened in hybrid mode.
- **Parameters used:** build: `documents, embedding, sparse_embedding, retrieval_mode, ids, url, api_key, collection_name`. Load: `collection_name, embedding, sparse_embedding, retrieval_mode, url, api_key`.
- **Stable ids:** `uuid5(POINT_ID_NAMESPACE, f"{source}::{page_content}")` so re-ingestion upserts instead of duplicating. Constant namespace UUID at module top.
- **Payload index** on the filter field (`metadata.<category>`, `PayloadSchemaType.KEYWORD`) created after build; creating it again is harmless. Without it Qdrant rejects filters.
- **Guards:** `build` with no chunks -> log `build_skipped`, raise `VectorStoreError`. `load` on a missing or empty collection -> log `collection_missing`, raise `VectorStoreError` that says to run ingestion once.
- **Errors:** every client or library failure -> `except Exception as error:  # <why>`, log with `event` + `collection`, `raise VectorStoreError(...) from error`.
- **Logs:** `vector_store_built` (collection, chunks), `vector_store_loaded` (collection), `retriever_created` (k, categories).
- **Module constants** (uppercase, with a one-line comment each): `POINT_ID_NAMESPACE`, `SPARSE_MODEL_NAME`, `CATEGORY_FIELD`.
- **Other vector databases:** keep the same six function names and the guards, errors and events; replace only the client and the store calls.
