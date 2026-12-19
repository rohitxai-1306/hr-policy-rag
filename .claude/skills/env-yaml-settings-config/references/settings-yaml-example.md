# settings.yaml example

Section and key names below are illustrations; use the project's own services. Keys, API keys, endpoints and URLs are not here - they stay in `.env`.

```yaml
# Non-secret settings. Keys, API keys, endpoints and URLs stay in .env.

# --- Model service ---
model:
  api_version: "2024-01-01"
  chat_deployment: my-chat-deployment
  embedding_deployment: my-embedding-deployment
  embedding_dimensions: 1536

# --- Reranker (optional; served by a provider such as OpenRouter) ---
rerank:
  model: vendor/rerank-model

# --- Object storage ---
storage:
  raw_container: raw-files
  cleaned_container: cleaned-files

# --- Vector store ---
vector_store:
  collection_name: main_collection

# --- Chunking (ingestion stage) ---
chunking:
  chunk_size: 500
  chunk_overlap: 60

# --- Retrieval (query stage) ---
retrieval:
  top_k: 5
  rerank_candidate_k: 12

# --- Logging ---
logging:
  file_path: logs/app.log
  file_max_megabytes: 5
  file_backup_count: 3

# --- Tracing (optional) ---
tracing:
  enabled: true            # copied into the environment by configure_tracing()
  agent_id: my-agent       # with environment: the tracing project is "<agent_id>-<environment>"
  environment: local
```

Matching `config.py` lines:

```python
    # --- settings.yaml: chunking ---
    CHUNK_SIZE = yaml_config["chunking"]["chunk_size"]
    CHUNK_OVERLAP = yaml_config["chunking"]["chunk_overlap"]

    # --- settings.yaml: retrieval ---
    TOP_K = yaml_config["retrieval"]["top_k"]
    RERANK_CANDIDATE_K = yaml_config["retrieval"]["rerank_candidate_k"]

    # --- settings.yaml: logging ---
    LOG_FILE_PATH = yaml_config["logging"]["file_path"]
    LOG_FILE_MAX_BYTES = yaml_config["logging"]["file_max_megabytes"] * 1024 * 1024
    LOG_FILE_BACKUP_COUNT = yaml_config["logging"]["file_backup_count"]

    # --- settings.yaml: reranker and tracing ---
    RERANK_MODEL = yaml_config["rerank"]["model"]
    TRACING_ENABLED = yaml_config["tracing"]["enabled"]
    TRACING_AGENT_ID = yaml_config["tracing"]["agent_id"]
    TRACING_ENVIRONMENT = yaml_config["tracing"]["environment"]
```

Typical `.env` counterpart (names only, one endpoint and one key per service):

```
MODEL_ENDPOINT=              MODEL_API_KEY=
PROVIDER_BASE_URL=           PROVIDER_API_KEY=         (the reranker provider's key and URL)
STORAGE_URL=                 STORAGE_CONNECTION_STRING=
VECTOR_STORE_URL=            VECTOR_STORE_API_KEY=
TRACING_ENDPOINT=            TRACING_API_KEY=
TELEMETRY_CONNECTION_STRING=
```
