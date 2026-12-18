"""Parse one blob from Azure Blob Storage into plain text, choosing the parser by file extension."""

import logging
from pathlib import PurePosixPath

from azure.storage.blob import ContainerClient

from src.ingestion.loader.document_loader import download_blob_bytes
from src.ingestion.parser.docx_parser import parse_docx
from src.ingestion.parser.pdf_parser import parse_pdf
from src.ingestion.parser.pptx_parser import parse_pptx
from src.utils.exceptions import DocumentLoadError, InvalidInputError

logger = logging.getLogger(__name__)

# File extension -> the function that turns that file's bytes into text.
PARSERS = {".pdf": parse_pdf, ".docx": parse_docx, ".pptx": parse_pptx}


def parse_blob(container: ContainerClient, blob_name: str) -> str:
    """Download a blob and return its plain text.

    .txt is decoded directly. Other formats go through the matching parser.
    Raises InvalidInputError for an unsupported extension and DocumentLoadError
    when the download fails or the file cannot be parsed.
    """
    extension = PurePosixPath(blob_name).suffix.lower()
    file_bytes = download_blob_bytes(container, container.container_name, blob_name)

    if extension == ".txt":
        return file_bytes.decode("utf-8")

    parser = PARSERS.get(extension)
    if parser is None:
        logger.error(
            "No parser for file extension",
            extra={"event": "parser_not_found", "blob_name": blob_name, "extension": extension},
        )
        raise InvalidInputError(f"unsupported file extension {extension!r}: {blob_name}")

    try:
        return parser(file_bytes)
    except Exception as error:  # third-party parsers raise many different errors on a bad file
        logger.error(
            "Could not parse file",
            extra={"event": "parse_failed", "blob_name": blob_name, "extension": extension},
        )
        raise DocumentLoadError(f"could not parse file: {blob_name}") from error
