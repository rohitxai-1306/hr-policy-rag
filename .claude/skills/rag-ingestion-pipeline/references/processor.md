# Processor (src/ingestion/processor.py)

Runs once to turn raw files of any format into processed JSON records, so files are parsed a single time and not on every vector-store rebuild. Sits directly in `src/ingestion/`, not in a subfolder.

## processor.py

```python
"""Processor: parse raw files to plain text once, and save them as JSON.

    raw container/<path>/file.pdf|docx|pptx|txt  --parse-->  cleaned container/<path>/file.json

The files are parsed a single time here, not on every vector-store rebuild.
The loader (load_processed_documents_from_blob) then reads the JSON back.
"""

import json
import logging
from pathlib import PurePosixPath

from azure.core.exceptions import AzureError

from src.core.config import settings
from src.ingestion.loader.document_loader import (
    extract_doc_category,
    get_container_client,
    list_blobs,
)
from src.ingestion.parser.blob_parser import parse_blob
from src.utils.exceptions import DocumentSaveError

logger = logging.getLogger(__name__)


def process_raw_to_json(
    raw_container_name: str = settings.AZURE_STORAGE_RAW_CONTAINER,
    cleaned_container_name: str = settings.AZURE_STORAGE_CLEANED_CONTAINER,
) -> int:
    """Parse every raw file (any supported format) and write it as a JSON record
    in the cleaned container. Returns how many records were written.

    The record holds exactly what load_processed_documents_from_blob() reads
    back: source, doc_category, text, raw_blob_path.
    """
    raw_container = get_container_client(raw_container_name)
    cleaned_container = get_container_client(cleaned_container_name)

    records_written = 0
    for blob in list_blobs(raw_container, raw_container_name, prefix=None):
        file_name = PurePosixPath(blob.name).name
        if "." not in file_name:
            continue  # not a file with an extension (for example a folder marker)

        text = parse_blob(raw_container, blob.name)
        record = {
            "source": file_name,
            "doc_category": extract_doc_category(text),
            "text": text,
            "raw_blob_path": f"{raw_container_name}/{blob.name}",
        }

        # Same folder, same name, with a .json extension.
        processed_blob_name = PurePosixPath(blob.name).with_suffix(".json").as_posix()
        try:
            cleaned_container.upload_blob(processed_blob_name, json.dumps(record, indent=2), overwrite=True)
        except AzureError as error:
            logger.error(
                "Could not save processed document",
                extra={"event": "processed_save_failed", "container": cleaned_container_name, "blob_name": processed_blob_name},
            )
            raise DocumentSaveError(f"could not save processed document: {processed_blob_name}") from error

        logger.info(
            "Processed raw document to JSON",
            extra={"event": "document_processed", "raw_blob": blob.name, "processed_blob": processed_blob_name},
        )
        records_written += 1

    logger.info(
        "Finished processing raw documents",
        extra={"event": "processing_finished", "records_written": records_written},
    )
    return records_written
```

## Swap points and rules

- **One public function:** `process_raw_to_json(raw_container_name=settings.<RAW>, cleaned_container_name=settings.<CLEANED>) -> int` returning the number of records written.
- **Module docstring** draws the flow: `raw container/<path>/file.pdf|docx|pptx|txt --parse--> cleaned container/<path>/file.json`.
- **Output path:** same folder and file name with `.json`: `PurePosixPath(blob.name).with_suffix(".json").as_posix()`.
- **Record keys:** `source` (file name), `<category>`, `text`, `raw_blob_path` (`f"{raw_container_name}/{blob.name}"`). `json.dumps(record, indent=2)`.
- **Skip** names without an extension (folder markers) with `continue`.
- **Idempotent:** `upload_blob(..., overwrite=True)`.
- **Errors:** upload `AzureError` -> log `processed_save_failed`, raise `DocumentSaveError(...) from error`. Parser errors propagate unchanged (one bad file stops the run; say so to the user).
- **Logs:** `info` per file (`document_processed`, `raw_blob`, `processed_blob`) and one summary (`processing_finished`, `records_written`).
- Reuses helpers from the loader; it never re-implements listing or downloading.
