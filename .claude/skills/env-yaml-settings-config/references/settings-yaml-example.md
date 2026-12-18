# settings.yaml example

Names below are typical; use the project's own services and values. Keys, API keys, endpoints and URLs are not here - they stay in `.env`.

```yaml
# Non-secret settings. Keys, API keys, endpoints and URLs stay in .env.

# --- Azure OpenAI ---
azure_openai:
  api_version: "2024-10-21"
  chat_deployment: gpt-5-mini
  embedding_deployment: text-embedding-3-small
  embedding_dimensions: 1536

# --- Reranker ---
rerank:
  deployment: Cohere-rerank-v4.0-fast

# --- Azure Blob Storage ---
storage:
  raw_container: raw-documents
  cleaned_container: cleaned-documents

# --- Vector store (Qdrant) ---
qdrant:
  collection_name: hr_policies
  noisy_collection_name: hr_policies_noisy_demo

# --- Chunking (ingestion stage) ---
chunking:
  chunk_size: 500
  chunk_overlap: 60

# --- Retrieval (query stage) ---
retrieval:
  top_k: 5
  rerank_candidate_k: 12

# --- LangSmith ---
langsmith:
  tracing: true
  agent_id: hr-policy-agent
  agent_environment: local
```

Matching `config.py` lines:

```python
    # --- settings.yaml: chunking ---
    CHUNK_SIZE = yaml_config["chunking"]["chunk_size"]
    CHUNK_OVERLAP = yaml_config["chunking"]["chunk_overlap"]

    # --- settings.yaml: retrieval ---
    TOP_K = yaml_config["retrieval"]["top_k"]
    RERANK_CANDIDATE_K = yaml_config["retrieval"]["rerank_candidate_k"]
```

Typical `.env` counterpart (names only):

```
AZURE_OPENAI_ENDPOINT=   AZURE_OPENAI_API_KEY=
AZURE_RERANK_ENDPOINT=   AZURE_RERANK_API_KEY=
AZURE_STORAGE_ACCOUNT_URL=   AZURE_STORAGE_CONNECTION_STRING=
QDRANT_URL=   QDRANT_API_KEY=
LANGSMITH_ENDPOINT=   LANGSMITH_API_KEY=
APPLICATION_INSIGHTS_CONNECTION_STRING=
```
