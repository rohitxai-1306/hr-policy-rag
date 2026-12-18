"""Splitter: chop each document into small, overlapping, searchable chunks.

Strategy: recursive character splitting. The splitter tries to cut at a paragraph
break first, then a line break, then a space, and only cuts inside a word as a last
resort, so chunks follow the natural shape of the text. Chunk size and overlap come
from settings.yaml (CHUNK_SIZE, CHUNK_OVERLAP). The overlap repeats the end of one
chunk at the start of the next, so a sentence on a boundary is not lost.
"""

import logging

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.core.config import settings
from src.utils.exceptions import ChunkingError

logger = logging.getLogger(__name__)


def split_into_chunks(
    documents: list[Document],
    chunk_size: int = settings.CHUNK_SIZE,
    chunk_overlap: int = settings.CHUNK_OVERLAP,
) -> list[Document]:
    """Split documents into small overlapping chunks.

    The metadata (source, policy_category, blob_path) is copied onto every chunk.
    Raises ChunkingError when the chunk settings are invalid or splitting fails.
    """
    if chunk_overlap >= chunk_size:
        logger.error(
            "Chunk overlap must be smaller than chunk size",
            extra={"event": "chunk_settings_invalid", "chunk_size": chunk_size, "chunk_overlap": chunk_overlap},
        )
        raise ChunkingError(f"chunk overlap ({chunk_overlap}) must be smaller than chunk size ({chunk_size})")

    if not documents:
        logger.warning("No documents to split", extra={"event": "chunking_skipped"})
        return []

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size, 
        chunk_overlap=chunk_overlap
        )

    try:
        chunks = text_splitter.split_documents(documents)
    except Exception as error:  # the splitter library raises several kinds of errors
        logger.error("Could not split documents", extra={"event": "chunking_failed", "documents": len(documents)})
        raise ChunkingError("could not split documents into chunks") from error

    logger.info(
        "Split documents into chunks",
        extra={
            "event": "documents_chunked",
            "documents": len(documents),
            "chunks": len(chunks),
            "chunk_size": chunk_size,
            "chunk_overlap": chunk_overlap,
        },
    )
    return chunks
