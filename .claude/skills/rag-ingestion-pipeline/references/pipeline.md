# Pipeline and entry point (src/ingestion/ingestion_pipeline.py and src/cli/ingest.py)

The pipeline does no work itself. It calls the loader, processor, chunking and vector store in order, decides what to skip, and logs the run. It sits directly in `src/ingestion/` next to `processor.py` (not in a subfolder, and named `ingestion_pipeline.py`, not `pipeline.py` or `ingestion.py`). The runnable entry point is a thin `ingest.py` inside `src/cli/` (a `cli/` folder, not a `cli.py` file), run with `python -m src.cli.ingest`. The app's own entry point is `src/main.py`.

## ingestion_pipeline.py

```python
"""Ingestion pipeline: the one place documents get loaded into the vector store. It runs the
other ingestion steps in order.

    local files
        -> raw container <prefix>/          (upload)
        -> cleaned container                (pdf/docx/pptx parsed to JSON once, by the processor)
        -> chunk -> embed -> vector store collections

Idempotent by default: a collection that already has points in it is left alone.
Pass force=True to rebuild it from scratch. src/cli/ingest.py is the runnable entry point.
The query app never ingests; it only connects to what this built.
"""

import glob
import logging
import os

from azure.core.exceptions import AzureError

from src.core.config import settings
from src.ingestion.chunking.splitter import split_into_chunks
from src.ingestion.loader.document_loader import (
    get_container_client,
    load_documents_from_blob,
    load_processed_documents_from_blob,
)
from src.ingestion.processor import process_raw_to_json
from src.service.retrieval.vector_store.qdrant_service import build_vector_store, collection_exists
from src.utils.exceptions import DocumentLoadError, DocumentSaveError, IndexingError

logger = logging.getLogger(__name__)

# Local files and the raw-container folder each group is uploaded to: (glob, prefix).
PRIMARY_FILES_GLOB = os.path.join("data", "*.txt")
PRIMARY_PREFIX = "primary/"
EXTRA_FILES_GLOB = os.path.join("data", "extra", "*")
EXTRA_PREFIX = "extra/"


def upload_corpus_to_blob() -> None:
    """Push the local files to the raw container. Overwrites, so storage stays in sync with the repo."""
    container_name = settings.AZURE_STORAGE_RAW_CONTAINER
    container = get_container_client(container_name)

    for files_glob, prefix in [(PRIMARY_FILES_GLOB, PRIMARY_PREFIX), (EXTRA_FILES_GLOB, EXTRA_PREFIX)]:
        file_paths = [path for path in glob.glob(files_glob) if os.path.isfile(path)]
        if not file_paths:
            logger.warning("No local files to upload", extra={"event": "upload_skipped", "pattern": files_glob})
            continue

        for file_path in file_paths:
            blob_name = f"{prefix}{os.path.basename(file_path)}"
            try:
                with open(file_path, "rb") as local_file:
                    container.upload_blob(blob_name, local_file, overwrite=True)
            except OSError as error:
                logger.error("Could not read local file", extra={"event": "local_file_read_failed", "file_path": file_path})
                raise DocumentLoadError(f"could not read local file: {file_path}") from error
            except AzureError as error:
                logger.error(
                    "Could not upload file",
                    extra={"event": "upload_failed", "container": container_name, "blob_name": blob_name},
                )
                raise DocumentSaveError(f"could not upload file: {blob_name}") from error

        logger.info(
            "Uploaded local files to the raw container",
            extra={"event": "corpus_uploaded", "container": container_name, "prefix": prefix, "count": len(file_paths)},
        )


def ingest_primary_collection(force: bool = False) -> None:
    """Build the clean collection the app connects to, from the raw text files under PRIMARY_PREFIX."""
    collection_name = settings.QDRANT_COLLECTION_NAME
    if collection_exists(collection_name) and not force:
        logger.info(
            "Collection already filled, skipping (use --force to rebuild)",
            extra={"event": "ingestion_skipped", "collection": collection_name},
        )
        return

    documents = load_documents_from_blob(prefix=PRIMARY_PREFIX)
    chunks = split_into_chunks(documents)
    build_vector_store(chunks, collection_name=collection_name)
    logger.info(
        "Ingested primary documents",
        extra={"event": "primary_ingested", "collection": collection_name, "documents": len(documents), "chunks": len(chunks)},
    )


def ingest_extended_collection(force: bool = False) -> None:
    """Build the collection that also holds the extra files (any format), for example to test retrieval against unrelated documents.

    Raw pdf, docx and pptx files are parsed into the cleaned container first:
    always when force is set, otherwise only when that container has no records yet.
    """
    collection_name = settings.QDRANT_EXTENDED_COLLECTION_NAME
    if collection_exists(collection_name) and not force:
        logger.info(
            "Collection already filled, skipping (use --force to rebuild)",
            extra={"event": "ingestion_skipped", "collection": collection_name},
        )
        return

    if force:
        process_raw_to_json()

    documents = load_processed_documents_from_blob()
    if not documents:
        logger.info("Cleaned container is empty, parsing raw files", extra={"event": "processing_needed"})
        process_raw_to_json()
        documents = load_processed_documents_from_blob()

    if not documents:
        logger.error(
            "Still no processed documents after parsing",
            extra={"event": "no_processed_documents", "container": settings.AZURE_STORAGE_CLEANED_CONTAINER},
        )
        raise IndexingError("no processed documents after parsing, check the raw container")

    chunks = split_into_chunks(documents)
    build_vector_store(chunks, collection_name=collection_name)
    logger.info(
        "Ingested extended documents",
        extra={"event": "extended_ingested", "collection": collection_name, "documents": len(documents), "chunks": len(chunks)},
    )


def run_ingestion(force: bool = False, primary: bool = True, extended: bool = True, upload: bool = True) -> None:
    """Run the selected steps in order: upload, primary collection, extended collection."""
    if upload:
        upload_corpus_to_blob()
    if primary:
        ingest_primary_collection(force=force)
    if extended:
        ingest_extended_collection(force=force)
    logger.info(
        "Ingestion finished",
        extra={"event": "ingestion_finished", "force": force, "primary": primary, "extended": extended, "upload": upload},
    )
```

## src/cli/ingest.py

```python
"""Run the ingestion pipeline once: upload files, parse, chunk, embed and fill the vector store.

    python -m src.cli.ingest                  # everything, skipping collections that already have points
    python -m src.cli.ingest --force          # rebuild the collections from scratch
    python -m src.cli.ingest --primary-only   # only the primary collection
    python -m src.cli.ingest --extended-only  # only the extended collection
    python -m src.cli.ingest --no-upload      # do not re-upload the local files
"""

import argparse
import sys

from src.core.config import check_settings, settings
from src.ingestion.ingestion_pipeline import run_ingestion
from src.utils.exceptions import AppError
from src.utils.logging import configure_logging, configure_telemetry


def parse_arguments() -> argparse.Namespace:
    """Read the command line flags."""
    parser = argparse.ArgumentParser(description="Load the documents into the vector store.")
    parser.add_argument("--force", action="store_true", help="rebuild collections that already have points")
    parser.add_argument("--primary-only", action="store_true", help="build only the primary collection")
    parser.add_argument("--extended-only", action="store_true", help="build only the extended collection")
    parser.add_argument("--no-upload", action="store_true", help="skip uploading the local files")
    return parser.parse_args()


def main() -> int:
    """Check settings, set up logging, run ingestion. Returns the exit code."""
    arguments = parse_arguments()
    check_settings()
    configure_logging(
        log_file_path=settings.LOG_FILE_PATH,
        log_file_max_bytes=settings.LOG_FILE_MAX_BYTES,
        log_file_backups=settings.LOG_FILE_BACKUP_COUNT,
    )
    configure_telemetry(settings.APPLICATION_INSIGHTS_CONNECTION_STRING)

    try:
        run_ingestion(
            force=arguments.force,
            primary=not arguments.extended_only,
            extended=not arguments.primary_only,
            upload=not arguments.no_upload,
        )
    except AppError as error:
        print(f"Ingestion failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

## Swap points and rules

- **Names are examples.** `PRIMARY_*`, `EXTRA_*` and the two `ingest_*_collection` functions stand for "the collections this project builds". Rename them for the domain (for example `ingest_faq_collection`) and add or remove collections, keeping one `ingest_<name>(force)` function per collection and the flags in `run_ingestion`.
- **Settings used:** the raw and cleaned container names, one collection name per collection (add the extra collection names to `.env` or `settings.yaml` per the settings skill). The folder prefixes and local globs are module constants at the top of the file, not settings, unless the user wants them configurable.
- **Skip rule:** every `ingest_*` function starts with `collection_exists(name) and not force` -> log `ingestion_skipped` -> return. Never re-embed a filled collection by accident; embedding costs money.
- **Processed route only when needed:** parse raw files with `process_raw_to_json()` on `force`, or when the cleaned container is empty; if it is still empty after parsing, log and raise `IndexingError`.
- **Order:** upload, then collections. Each step is independent through a flag so a partial rerun is cheap.
- **Errors:** upload read failure `DocumentLoadError`, upload write failure `DocumentSaveError`, nothing to index `IndexingError`. Errors from the called modules propagate unchanged; the pipeline does not re-wrap them.
- **No settings check inside the pipeline.** `check_settings()` runs once in the entry point.
- **Entry point rules:** parse flags, `check_settings()`, `configure_logging(...)` with the log-file settings, `configure_telemetry(...)`, call `run_ingestion`, catch `AppError` only, print one line to standard error and return exit code 1. Print is allowed here because this is the program's own output.
- **Test with fakes:** patch `get_container_client` with a fake container that has `upload_blob`, patch `collection_exists`, `build_vector_store`, the two loaders and `process_raw_to_json`, then check: first run builds both collections, a filled collection is skipped, `force` rebuilds, empty processed documents raise `IndexingError`.
