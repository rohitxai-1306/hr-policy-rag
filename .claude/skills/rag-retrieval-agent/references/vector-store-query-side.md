# Vector store: the query side (src/service/retrieval/vector_store/<store>_service.py)

The service module itself (client, `collection_exists`, `build_vector_store`, `stable_chunk_id`, `load_vector_store`, `get_retriever`) is written once and shown in full in the **rag-ingestion-pipeline** skill, `references/vector-store.md`. The query side only uses two of its functions and must not call `build_vector_store`:

| Function | Used by | What the query side relies on |
|---|---|---|
| `load_vector_store(collection_name)` | `build_agent()` in the retrieval pipeline | Connects to an **existing** collection, no embedding, no upsert. Raises `VectorStoreError` when the collection is missing or empty, with a message telling the operator to run ingestion once. |
| `get_retriever(vector_store, k, filter_categories)` | the search tool | Returns a LangChain retriever for the top `k` chunks. `filter_categories` restricts results to an allow-list of category values (needs a payload index on that field, created during ingestion). |

Rules:
- **The query side never ingests.** If the collection is empty, fail early with a clear message. Do not bootstrap ingestion from the chat or the app: ingestion is a separate command with its own cost and its own errors.
- **Hybrid search** (dense + sparse) is a property of how the collection was built and how it is opened (`RetrievalMode.HYBRID` in both `build_vector_store` and `load_vector_store`). Keep them in step.
- **Ask for more than you need:** `get_retriever(vector_store, k=settings.RERANK_CANDIDATE_K)`, then let the reranker cut to `TOP_K`.
- Search errors raised by the store client are not wrapped by `get_retriever`; the tool wraps `retriever.invoke(...)` and raises `VectorStoreError`.

Folder rule: `retrieval/vector_store/` holds the store service, `retrieval/reranker/` holds reranking, and `retrieval/retrieval_pipeline.py` sits directly in `retrieval/`. Each folder has an empty `__init__.py`.
