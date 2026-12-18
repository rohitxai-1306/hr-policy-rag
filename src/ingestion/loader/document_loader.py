"""Document loader: read documents out of Azure Blob Storage.

Two readers, nothing else:
  load_documents_from_blob()            - the raw .txt HR policies (raw container)
  load_processed_documents_from_blob()  - the parsed JSON records (cleaned container)

Binary formats (.pdf/.docx/.pptx) are parsed by the processor, not here -
this file only loads text that is already text.
"""

import json
import logging

from azure.core.exceptions import AzureError
from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobServiceClient, ContainerClient
from langchain_core.documents import Document

from src.core.config import settings
from src.utils.exceptions import DocumentLoadError

logger = logging.getLogger(__name__)

# A LangChain Document holds two things:
#   1) page_content: the text of the document
#   2) metadata: a dictionary about it, such as the source and policy category


def get_container_client(container_name: str) -> ContainerClient:
    """Open a container. Uses the connection string when set, else the account URL with Azure sign-in."""
    if settings.AZURE_STORAGE_CONNECTION_STRING:
        service = BlobServiceClient.from_connection_string(settings.AZURE_STORAGE_CONNECTION_STRING)
    else:
        service = BlobServiceClient(settings.AZURE_STORAGE_ACCOUNT_URL, credential=DefaultAzureCredential())
    return service.get_container_client(container_name)


def list_blobs(container: ContainerClient, container_name: str, prefix: str | None) -> list:
    """List blobs, turning a storage failure into a DocumentLoadError."""
    try:
        return list(container.list_blobs(name_starts_with=prefix))
    except AzureError as error:
        logger.error("Could not list blobs", extra={"event": "blob_list_failed", "container": container_name})
        raise DocumentLoadError(f"could not list blobs in container: {container_name}") from error


def download_blob_bytes(container: ContainerClient, container_name: str, blob_name: str) -> bytes:
    """Download one blob, turning a storage failure into a DocumentLoadError."""
    try:
        return container.download_blob(blob_name).readall()
    except AzureError as error:
        logger.error(
            "Could not download blob",
            extra={"event": "blob_download_failed", "container": container_name, "blob_name": blob_name},
        )
        raise DocumentLoadError(f"could not download blob: {blob_name}") from error


def extract_policy_category(text: str) -> str:
    """Every policy file starts with a 'Policy Category: X' (or 'Category: X') line. Pull X out."""
    for line in text.splitlines()[:5]:
        stripped = line.strip().lower()
        if stripped.startswith("policy category:") or stripped.startswith("category:"):
            return line.split(":", 1)[1].strip()
    return "Unknown"


def load_documents_from_blob(
    container_name: str = settings.AZURE_STORAGE_RAW_CONTAINER,
    prefix: str | None = None,
) -> list[Document]:
    """Download every .txt blob in the raw container (optionally under a prefix).

    Returns one Document per file with source, policy category and blob path metadata.
    """
    container = get_container_client(container_name)

    documents = []
    for blob in list_blobs(container, container_name, prefix):
        if not blob.name.endswith(".txt"):
            continue
        text = download_blob_bytes(container, container_name, blob.name).decode("utf-8")
        documents.append(Document(
            page_content=text,
            metadata={
                "source": blob.name.rsplit("/", 1)[-1],
                "policy_category": extract_policy_category(text),
                "blob_path": f"{container_name}/{blob.name}",
            },
        ))
    logger.info(
        "Loaded raw documents from blob storage",
        extra={"event": "raw_documents_loaded", "container": container_name, "count": len(documents)},
    )
    return documents


def load_processed_documents_from_blob(
    container_name: str = settings.AZURE_STORAGE_CLEANED_CONTAINER,
    prefix: str | None = None,
) -> list[Document]:
    """Read the JSON records the processor wrote to the cleaned container.

    No parsing here - just reading already-parsed text out of JSON.
    """
    container = get_container_client(container_name)

    documents = []
    for blob in list_blobs(container, container_name, prefix):
        if not blob.name.endswith(".json"):
            continue
        try:
            record = json.loads(download_blob_bytes(container, container_name, blob.name))
            document = Document(
                page_content=record["text"],
                metadata={
                    "source": record["source"],
                    "policy_category": record["policy_category"],
                    "blob_path": record["raw_blob_path"],
                },
            )
        except (json.JSONDecodeError, KeyError) as error:
            logger.error(
                "Processed record is not valid",
                extra={"event": "processed_record_invalid", "container": container_name, "blob_name": blob.name},
            )
            raise DocumentLoadError(f"invalid processed record: {blob.name}") from error
        documents.append(document)
    logger.info(
        "Loaded processed documents from blob storage",
        extra={"event": "processed_documents_loaded", "container": container_name, "count": len(documents)},
    )
    return documents
