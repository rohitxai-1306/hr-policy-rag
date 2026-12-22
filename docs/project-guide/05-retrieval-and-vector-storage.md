# 05. Retrieval and vector storage

## What is stored

- Qdrant Cloud stores one point for each chunk.
- A point has a meaning vector, a keyword vector, the text and its metadata.
- The point ID is made from the file name and the chunk text.
- So ingesting the same chunk twice updates it instead of copying it.

## Collections

| Name | Content | Used by |
| --- | --- | --- |
| `hr_policies` | HR policies | The app |
| `hr_policies_noisy_demo` | HR policies and unrelated files | Testing |

## Index for filtering

- Ingestion creates a keyword index on `metadata.policy_category`.
- Qdrant Cloud needs that index to filter by category.

## Search for one question

1. The question is turned into a meaning vector and a keyword vector.
2. Qdrant searches both, only inside the 10 HR categories.
3. The 12 best chunks come back (`retrieval.rerank_candidate_k`).
4. The reranker keeps 5 (`retrieval.top_k`).

## Connection

- `.env` holds `QDRANT_URL` and `QDRANT_API_KEY`.
- The app only reads the collection and never ingests.
- The app refuses to start if `hr_policies` is missing or empty.
- The client's version check is switched off, because Qdrant Cloud runs a newer server than the client.

## Code

- `src/service/retrieval/vector_store/qdrant_service.py` builds and opens the collections.
- `src/service/retrieval/retrieval_pipeline.py` connects the store, the search tool and the agent.
