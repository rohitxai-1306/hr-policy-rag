"""Ingestion pipeline: the one place documents get loaded into Qdrant. It runs the other
ingestion steps in order.

    local data/ files
        -> Azure Blob raw container  hr-policies/  and  other-data/   (upload)
        -> Azure Blob cleaned container   (pdf/docx/pptx parsed to JSON once, by the processor)
        -> chunk -> embed -> Qdrant collections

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

# Local files and the raw-container folder each one is uploaded to.
HR_FILES_GLOB = os.path.join("data", "*.txt")
HR_PREFIX = "hr-policies/"
NOISE_FILES_GLOB = os.path.join("data", "noise", "*")
NOISE_PREFIX = "other-data/"


def upload_corpus_to_blob() -> None:
    """Push the local data/ files to the raw container. Overwrites, so storage stays in sync with the repo."""
    container_name = settings.AZURE_STORAGE_RAW_CONTAINER
    container = get_container_client(container_name)

    for files_glob, prefix in [(HR_FILES_GLOB, HR_PREFIX), (NOISE_FILES_GLOB, NOISE_PREFIX)]:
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


def ingest_hr_policies(force: bool = False) -> None:
    """Build the clean HR-only collection the app connects to."""
    collection_name = settings.QDRANT_COLLECTION_NAME
    if collection_exists(collection_name) and not force:
        logger.info(
            "Collection already filled, skipping (use --force to rebuild)",
            extra={"event": "ingestion_skipped", "collection": collection_name},
        )
        return

    documents = load_documents_from_blob(prefix=HR_PREFIX)
    chunks = split_into_chunks(documents)
    build_vector_store(chunks, collection_name=collection_name)
    logger.info(
        "Ingested HR documents",
        extra={"event": "hr_ingested", "collection": collection_name, "documents": len(documents), "chunks": len(chunks)},
    )


def ingest_noisy_corpus(force: bool = False) -> None:
    """Build the mixed HR + noise collection, so a later stage can test retrieval against cross-domain noise.

    Raw pdf, docx and pptx files are parsed into the cleaned container first:
    always when force is set, otherwise only when that container has no records yet.
    """
    collection_name = settings.QDRANT_NOISY_COLLECTION_NAME
    if collection_exists(collection_name) and not force:
        logger.info(
            "Collection already filled, skipping (use --force to rebuild)",
            extra={"event": "ingestion_skipped", "collection": collection_name},
        )
        return

    # Only these two folders belong to the corpus; stray blobs elsewhere are ignored.
    corpus_prefixes = (HR_PREFIX, NOISE_PREFIX)

    if force:
        for prefix in corpus_prefixes:
            process_raw_to_json(prefix=prefix)

    documents = []
    for prefix in corpus_prefixes:
        documents += load_processed_documents_from_blob(prefix=prefix)
    if not documents:
        logger.info("Cleaned container is empty, parsing raw files", extra={"event": "processing_needed"})
        for prefix in corpus_prefixes:
            process_raw_to_json(prefix=prefix)
            documents += load_processed_documents_from_blob(prefix=prefix)

    if not documents:
        logger.error(
            "Still no processed documents after parsing",
            extra={"event": "no_processed_documents", "container": settings.AZURE_STORAGE_CLEANED_CONTAINER},
        )
        raise IndexingError("no processed documents after parsing, check the raw container")

    chunks = split_into_chunks(documents)
    build_vector_store(chunks, collection_name=collection_name)
    logger.info(
        "Ingested HR and noise documents",
        extra={"event": "noisy_ingested", "collection": collection_name, "documents": len(documents), "chunks": len(chunks)},
    )


def run_ingestion(force: bool = False, hr: bool = True, noisy: bool = True, upload: bool = True) -> None:
    """Run the selected ingestion steps in order: upload, clean HR collection, noisy collection."""
    if upload:
        upload_corpus_to_blob()
    if hr:
        ingest_hr_policies(force=force)
    if noisy:
        ingest_noisy_corpus(force=force)
    logger.info(
        "Ingestion finished",
        extra={"event": "ingestion_finished", "force": force, "hr": hr, "noisy": noisy, "upload": upload},
    )
