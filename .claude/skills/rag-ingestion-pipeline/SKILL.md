---
name: rag-ingestion-pipeline
description: >-
  House pattern for the ingestion side of a RAG app in Python - src/ingestion with loader, parser, processor, chunking and embedding folders, plus a vector store service under src/service/retrieval, all sharing src/core/config.py settings and the shared exceptions and JSON logging. Defines exact folder layout, file and function names, docstring style, error handling (library error -> log with event -> raise AppError from error), logging events, idempotent writes, hybrid dense+sparse vector store and the testing method. Use whenever building, scaffolding, extending or reviewing document ingestion, a document loader, PDF/DOCX/PPTX parsing, a raw-to-JSON processor, text chunking or splitter, embeddings module, a vector store service, retriever, "ingest documents", "load from object storage", or "build the RAG pipeline" - even if the user names only one of these pieces. Domain independent; the reference code uses one provider per piece and swaps to others by changing only the SDK calls.
---

# RAG ingestion pipeline pattern

Build the ingestion side of a RAG app so every project ends up with the same shape: same folders, same function names, same error and logging behaviour. A reader who knows one project should find everything in the same place in the next. Copy the canonical code in `references/` and change only the swap points; do not redesign it.

Configuration (`.env` + `settings.yaml` + `config.py`) follows the **env-yaml-settings-config** skill, and exceptions and logging follow the **app-logging-and-exceptions** skill. Read them if `src/core/` or `src/utils/` do not exist yet.

## Layout

```
src/
├── core/        config.py, settings.yaml            (env-yaml-settings-config skill)
├── cli/         ingest.py (python -m src.cli.ingest)   -> references/pipeline.md
│                chat.py (query side, one file per command)
├── main.py      app entry point
├── utils/       exceptions.py, logging.py, tracing.py  (app-logging-and-exceptions skill; errors and events: references/errors-and-events.md)
├── ingestion/
│   ├── loader/      document_loader.py               -> references/loader.md
│   ├── parser/      pdf_parser.py, docx_parser.py, pptx_parser.py, blob_parser.py
│   │                                                 -> references/parser.md
│   ├── processor.py                                  -> references/processor.md
│   ├── ingestion_pipeline.py                         -> references/pipeline.md (runs all the steps)
│   ├── chunking/    splitter.py                      -> references/chunking.md
│   └── embedding/   embedding.py                     -> references/embedding.md
└── service/
    └── retrieval/
        ├── vector_store/  qdrant_service.py          -> references/vector-store.md
        ├── reranker/      reranking.py               (query side, not covered by this skill)
        └── retrieval_pipeline.py                     (query side: build the agent, ask())
```

The query side (`reranker/`, `retrieval_pipeline.py`, an `agent/` package, a `gateway/client.py` for the chat model, `cli/chat.py`) shares the layout rules below but is outside this skill: it only reads what ingestion built and never ingests.

`src/cli/ingest.py` is the thin runnable entry point for `ingestion_pipeline.py` (command-line code lives in a `cli/` folder, one file per command, never a `cli.py` file); `src/main.py` is the app's own entry point. Every folder has an empty `__init__.py`. Folders are singular nouns by role (`loader`, `parser`, `chunking`, `embedding`). The processor and the pipeline (`ingestion_pipeline.py`, named after its job so it is not confused with the retrieval pipeline) sit directly in `ingestion/`. The vector store service is **not** under `ingestion/`: ingestion only calls its `build_vector_store`; the query side calls `load_vector_store` and `get_retriever`. The folder is always `vector_store/` and the file is named after the store: `<store>_service.py`.

## Data flow

```
raw container --list/download--> processor --parse_blob()--> JSON record --> cleaned container
cleaned container --load_processed_documents_from_blob()--> Documents
Documents --split_into_chunks()--> chunks --build_vector_store() (embeds dense + sparse)--> vector store
query side: load_vector_store() --> get_retriever()
```

`ingestion_pipeline.run_ingestion()` runs all of this in order and skips collections that already have points unless `force` is set. Parsing happens once in the processor so rebuilding the vector store never re-parses files. Plain `.txt` can also be read directly by `load_documents_from_blob()`.

## Build order

1. `utils/exceptions.py`, `utils/logging.py` (templates in the app-logging-and-exceptions skill; this pipeline's errors and events in `references/errors-and-events.md`).
2. `core/config.py` + `settings.yaml` (other skill). Settings used here: storage connection/URL and the two container names, embedding endpoint/key/API version/deployment/dimensions, vector store URL/key/collection names, `CHUNK_SIZE`, `CHUNK_OVERLAP`, `TOP_K`.
3. loader, parser, processor, chunking, embedding, vector store service, then `ingestion_pipeline.py` and `cli/ingest.py` (`references/pipeline.md`), in that order, each from its reference file.
4. The entry points (`src/cli/ingest.py`, and `src/main.py` for the app) call `check_settings()`, `configure_logging(...)` (with the log-file settings), `configure_telemetry(...)`. An entry point that also calls a model adds `configure_tracing()`; ingestion does not. Settings are checked once there, never inside the pipeline.
5. Dependencies in both `requirements.txt` and `pyproject.toml`: `python-dotenv pyyaml langchain langchain-core langchain-openai langchain-text-splitters langchain-qdrant qdrant-client fastembed azure-core azure-identity azure-storage-blob azure-monitor-opentelemetry pypdf python-docx python-pptx`. Replace the vendor ones if the stack differs.

## Coding pattern (applies to every module)

**File shape, in this order:**
1. Module docstring: first line "Name: what it does". Then, when there are several entry points, list them with a dash and a short phrase. End with what the module deliberately does *not* do.
2. Imports in three blocks separated by one blank line: standard library, third-party, `from src...`. Alphabetical inside a block. No `*` imports.
3. `logger = logging.getLogger(__name__)`.
4. Module constants in UPPER_CASE with a one-line comment above each.
5. Functions, helpers first, public entry points after.

**Functions:**
- Type hints on every parameter and the return. `str | None`, `list[Document]` style (Python 3.12).
- Defaults for configurable values reference settings: `container_name: str = settings.X`. No literals for names, sizes or URLs.
- Docstring on every function. First line one sentence ending with a period. Add a second paragraph for what is returned or raised when not obvious ("Raises DocumentLoadError when ...").
- Names say what they do: `load_*`, `parse_*`, `process_*`, `split_*`, `embed_*`, `build_*`, `get_*`, `*_exists`. Parameters: `file_bytes`, `blob_name`, `container_name`, `collection_name`, `documents`, `chunks`, `texts`. Loop variables are words (`blob`, `chunk`, `document`), never `i`, `b`, `x`.
- Helpers other modules reuse are public (no leading underscore).
- Imports of heavy optional libraries inside the function only for telemetry; everywhere else at the top.

**Error handling (identical in every module):**
```python
try:
    result = client.call(...)
except SpecificError as error:          # the library's own error type when one exists
    logger.error("Could not <do thing>", extra={"event": "<thing>_failed", "<context>": value})
    raise AppSpecificError(f"could not <do thing>: {identifier}") from error
```
- Catch the library's specific error. Use `except Exception as error:  # <one-line why>` only around third-party code that raises many kinds (parsers, splitter, embedding and vector store clients) and always add that comment.
- Always `from error`. The message is lowercase, short, and names the container, blob, collection or file.
- Validate input before the work (empty list, overlap >= size, missing collection) and fail or return early with a log line.
- Never swallow an error and never return `None` for a failure.

**Logging (see the app-logging-and-exceptions skill):** `info` with counts after success, `warning` for empty input, `error` right before each raise; every line has `extra={"event": ...}`; no document text, keys or connection strings; no `print()`.

**Idempotent by design:** the pipeline skips a collection that already has points unless `force`; processor uploads with `overwrite=True`; vector points use stable ids (`uuid5` of source + text); the payload index call is repeatable. Running ingestion twice must not duplicate or fail.

**Hybrid search by default:** dense (meaning) + sparse BM25 (keywords), written inline with explicit parameters in both build and load.

## Where each setting lives

`.env`: keys, endpoints, URLs, connection strings. `settings.yaml`: deployment names, API version, dimensions, container and collection names, chunk size/overlap, top-k, tracing flags. Chunking is an ingestion setting (`chunking:`); top-k is retrieval (`retrieval:`).

## Swapping vendors

Keep file names, function names, error types, event names and the metadata contract. Change only the SDK calls inside:

| Piece | Reference implementation | Alternatives (same shape) |
|---|---|---|
| Storage | Azure Blob (`get_container_client`, `list_blobs`, `download_blob_bytes`) | S3, GCS: same three helpers |
| Embeddings | Azure OpenAI `text-embedding-3-small`, 1536 | any provider; keep `get_embeddings_model`, `embed_texts`, the dimension check |
| Vector store | Qdrant hybrid | pgvector, Pinecone, Azure AI Search: same six functions, guards and events |

## Verify without cloud access

- `python -m py_compile` every new file, then import `main.py`.
- Processor and parser: a fake container class (`list_blobs(name_starts_with=None)`, `download_blob(name).readall()`, `upload_blob(name, data, overwrite=False)`), patch `get_container_client`, build a docx and a pptx in memory with python-docx / python-pptx, run `process_raw_to_json`, check output paths, keys and that a corrupt PDF raises `DocumentLoadError` and a `.zip` raises `InvalidInputError`.
- Chunking: a long sample document; check chunk count, max length <= size, metadata copied, empty list returns `[]`, overlap >= size raises `ChunkingError`.
- Embedding: build the model (no network), then fake `embed_documents` to test the empty, correct and wrong-dimension cases.
- Pipeline: patch the collaborators (container, `collection_exists`, `build_vector_store`, loaders, processor) with fakes; check build, skip, `force` and the empty-documents error (details in `references/pipeline.md`).
- Vector store: `QdrantClient(":memory:")` patched into `get_qdrant_client` to test `collection_exists`, the missing-collection error and `stable_chunk_id` repeatability. Building a real collection needs network and the sparse model download; say it was not run.
- Report honestly what was and was not exercised against real services.

## Working rules

- Build only the modules the user asked for, with only the settings they have; do not invent variables or tunables.
- Do not add pydantic, wrappers, base classes or frameworks around any of this.
- When a user pastes reference code from another stack, port its logic into this shape; the references show style, they are not to be copied verbatim.
