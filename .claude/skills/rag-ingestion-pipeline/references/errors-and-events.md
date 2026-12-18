# Errors and log events for the ingestion pipeline

Templates for `src/utils/exceptions.py` and `src/utils/logging.py`, the try / log / raise pattern and the logging rules live in the **app-logging-and-exceptions** skill. Read it if those files do not exist yet. This page only lists what the ingestion modules raise and log.

## Errors (add each to `exceptions.py` as an `AppError` subclass)

| Failure | Raise |
|---|---|
| required setting missing | `MissingSettingError(setting_name)` |
| storage list/download failed, corrupt file, bad processed JSON | `DocumentLoadError` |
| unsupported file extension / bad ingest target | `InvalidInputError` |
| processed JSON could not be written | `DocumentSaveError` |
| invalid chunk settings, splitter failed | `ChunkingError` |
| embedding model missing/failed, wrong vector size | `EmbeddingError` |
| vector store missing, empty, build/search failed | `VectorStoreError` |
| pipeline found nothing to index after parsing | `IndexingError` |

Create only the ones the modules you build actually raise.

## Log events (snake_case, always in `extra={"event": ...}`)

| Module | info | warning | error |
|---|---|---|---|
| loader | `raw_documents_loaded`, `processed_documents_loaded` | | `blob_list_failed`, `blob_download_failed`, `processed_record_invalid` |
| parser | | | `parser_not_found`, `parse_failed` |
| processor | `document_processed`, `processing_finished` | | `processed_save_failed` |
| chunking | `documents_chunked` | `chunking_skipped` | `chunk_settings_invalid`, `chunking_failed` |
| embedding | `embeddings_model_ready`, `texts_embedded` | `embedding_skipped` | `embeddings_model_failed`, `embedding_failed`, `embedding_dimension_mismatch` |
| pipeline | `corpus_uploaded`, `primary_ingested`, `extended_ingested`, `ingestion_finished` | `upload_skipped`, `ingestion_skipped` (info), `processing_needed` (info) | `local_file_read_failed`, `upload_failed`, `no_processed_documents` |
| vector store | `vector_store_built`, `vector_store_loaded`, `retriever_created` | | `collection_check_failed`, `collection_missing`, `vector_store_load_failed`, `build_skipped`, `vector_store_build_failed` |

Context fields used: `container`, `collection`, `blob_name`, `count`, `documents`, `chunks`, `chunk_size`, `chunk_overlap`, `texts`, `k`. Never `name` (clashes with the log record).
